"""跨工具接入。只使用临时项目，客户端包不得采集工作区内容。"""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    from test_fengchao_cli import ROOT, run_cli, run_git, tree_digest, fengchao as fc
except ImportError:
    from .test_fengchao_cli import ROOT, run_cli, run_git, tree_digest, fengchao as fc


ALL = {"codex", "claude-app", "claude-code", "antigravity", "opencode", "deepseek-harness",
       "kimi-code", "kimi", "zcode", "qoder", "pi", "cursor", "agents"}
SHARED = {"codex", "antigravity", "deepseek-harness", "kimi-code", "zcode", "pi", "agents"}
ENTRY = "skills/fengchao-business-memory/SKILL.md"


class AgentLifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="agents 临时 ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.p = self.root/"project"
        self.p.mkdir()
        self.memory = self.p/"fengchao"

    def cli(self, *args, **kw):
        return run_cli(self.p, *args, **kw)

    def catalog(self):
        result = json.loads(self.cli("agents", "--format", "json").stdout)
        self.assertEqual(fc.__version__, result["version"])
        rows = result["agents"]
        self.assertEqual(len(ALL), len(rows))
        self.assertEqual(ALL, {r["id"] for r in rows})
        return {r["id"]: r for r in rows if r["selected"]}

    def test_every_requested_spelling_and_coexistence(self):
        self.assertFalse(self.catalog())
        self.assertEqual([], list(self.p.iterdir()))
        labels = ("codex,claude,claude code ,antigravity, opencode,deepseek harness,kimi code ,"
                  "kimi,zcode,qoder,pi，Cursor,AGENTS.md,Pi,PI")
        self.cli("init", "--agents", labels)
        rows = self.catalog()
        self.assertEqual(ALL, set(rows))
        for key in ALL:
            self.assertEqual("manual_import" if key in ("kimi", "claude-app") else "configured",
                             rows[key]["state"])
        for key in SHARED:
            self.assertEqual(["AGENTS.md", ".agents/"+ENTRY], rows[key]["paths"])
        for folder in (".agents", ".qoder", ".claude", ".opencode"):
            entry = self.p/folder/ENTRY
            self.assertIn(".fengchao/skill/SKILL.md", entry.read_text())
            self.assertIn(".fengchao/config.yaml", entry.read_text())
            self.assertEqual([entry], list(entry.parent.iterdir()))
        self.assertEqual(1, (self.p/"AGENTS.md").read_text().count(fc.MARKER_START))
        self.assertEqual(1, (self.p/"CLAUDE.md").read_text().count(fc.MARKER_START))
        self.assertEqual(1, (self.p/".claude/settings.json").read_text().count("hook stop-gate"))
        self.assertTrue((self.p/".cursor/rules/fengchao.mdc").is_file())
        self.assertFalse((self.p/".codex").exists())
        self.assertFalse(list(self.p.rglob("*.zip")))
        before = tree_digest(self.p)
        self.cli("upgrade", "--agents", "all")
        self.assertEqual(before, tree_digest(self.p))
        self.cli("disable")
        self.assertFalse((self.p/"AGENTS.md").exists())
        self.assertTrue(all(r["state"] == "disabled" for r in self.catalog().values()))
        self.cli("enable")
        self.assertEqual(before, tree_digest(self.p))
        self.cli("uninstall")
        self.assertEqual([self.memory], list(self.p.iterdir()))

    def test_project_detection_and_individual_install(self):
        for marker, key in ((".dsh", "deepseek-harness"), (".agent", "antigravity"),
                            (".antigravity", "antigravity"), (".kimi-code", "kimi-code"),
                            (".kimi", "kimi-code"), (".zcode", "zcode"), (".pi", "pi"),
                            (".qoder", "qoder"), (".codex", "codex"), (".agents", "agents")):
            with self.subTest(marker=marker):
                folder = self.root/marker
                (folder/marker).mkdir(parents=True)
                run_cli(folder, "init")
                result = json.loads(run_cli(folder, "agents", "--format", "json").stdout)
                self.assertEqual([key], [r["id"] for r in result["agents"] if r["selected"]])
                self.assertTrue((folder/"AGENTS.md").is_file())
                self.assertTrue((folder/(".qoder" if key == "qoder" else ".agents")/ENTRY).is_file())
                self.assertFalse((folder/".claude").exists())
                run_cli(folder, "uninstall")
                self.assertFalse((folder/"AGENTS.md").exists())

    def test_additional_agents_do_not_reset_existing_choices(self):
        self.cli("init", "--agents", "cursor", "--language", "en", "--memory-root", "My files", "--no-hooks")
        self.cli("conversation", "--title", "Archive", "--summary", "Confirmed", "--confirmed-fact", "Desk=Blue")
        before = tree_digest(self.p/"My files")
        self.cli("upgrade")
        self.assertEqual({"cursor"}, set(self.catalog()))
        self.cli("upgrade", "--agents", "DSh, agy, Kimi_Code, pi, z-code, qoder,Claude-Code")
        self.assertEqual({"cursor", "deepseek-harness", "antigravity", "kimi-code", "pi",
                          "zcode", "qoder", "claude-code"}, set(self.catalog()))
        self.assertIn("My files/FENGWANG.md", (self.p/"AGENTS.md").read_text())
        self.assertFalse((self.p/".claude/settings.json").exists())
        self.cli("disable")
        self.cli("upgrade", "--agents", "all")
        self.assertFalse((self.p/"AGENTS.md").exists())
        self.cli("enable")
        self.assertEqual(ALL, set(self.catalog()))
        self.assertEqual(before, tree_digest(self.p/"My files"))
        self.assertEqual("Blue", json.loads(self.cli("fengwang", "--query", "Desk", "--format", "json")
                                            .stdout)["results"][0]["description"])
        self.cli("check")

    def test_legacy_claude_code_and_app_have_separate_paths(self):
        self.cli("init", "--agents", "claude-app,kimi")
        self.assertEqual({"claude-app", "kimi"}, set(self.catalog()))
        self.assertEqual({".fengchao", "fengchao"}, {p.name for p in self.p.iterdir()})
        self.cli("upgrade", "--agents", "Claude Code")
        self.assertTrue((self.p/".claude/settings.json").exists())
        self.assertFalse((self.p/"AGENTS.md").exists())
        self.cli("upgrade", "--agents", "Kimi Code")
        self.assertTrue((self.p/".agents"/ENTRY).exists())
        self.cli("uninstall")
        self.cli("init", "--agents", "claude")
        self.assertTrue((self.p/".claude/settings.json").is_file())
        self.assertIn("claude-code", self.catalog())

    def test_repeated_init_by_another_agent_keeps_the_first_setup(self):
        self.cli("init", "--agents", "claude-code", "--memory-root", "Journal", "--no-hooks",
                 "--language", "en", "--project-name", "Example")
        before = tree_digest(self.p/"Journal")
        self.cli("init", "--agents", "Pi,Qoder")
        self.cli("init")
        self.assertEqual({"claude-code", "pi", "qoder"}, set(self.catalog()))
        self.assertIn("Journal/FENGWANG.md", (self.p/"AGENTS.md").read_text())
        self.assertFalse((self.p/".claude/settings.json").exists())
        self.assertFalse(self.memory.exists())
        self.assertEqual(before, tree_digest(self.p/"Journal"))
        all_files = tree_digest(self.p)
        for flags in (("--memory-root", "new"), ("--memory-only",), ("--language", "zh-CN")):
            self.assertNotEqual(0, self.cli("init", *flags, check=False).returncode)
            self.assertEqual(all_files, tree_digest(self.p))
        self.cli("uninstall")
        self.assertEqual([self.p/"Journal"], list(self.p.iterdir()))

    def test_opencode_jsonc_does_not_get_shadowed(self):
        user_settings = self.p/"opencode.jsonc"
        data = b'// local instructions\r\n{"instructions": ["my-file.md"]}\r\n'
        user_settings.write_bytes(data)
        self.assertIn("opencode.jsonc", self.cli("init").stdout)
        self.assertEqual({"opencode"}, set(self.catalog()))
        self.assertTrue((self.p/".opencode"/ENTRY).is_file())
        self.cli("upgrade", "--agents", "all")
        self.cli("disable")
        self.cli("enable")
        self.assertFalse((self.p/"opencode.json").exists())
        self.cli("uninstall")
        self.assertEqual(data, user_settings.read_bytes())

    def test_codex_migration_only_removes_generated_entry(self):
        self.cli("init", "--agents", "codex")
        old, new = self.p/".codex"/ENTRY, self.p/".agents"/ENTRY
        old.parent.mkdir(parents=True)
        new.rename(old)
        self.assertEqual("review", self.catalog()["codex"]["state"])
        original = old.read_bytes()
        self.cli("upgrade")
        self.assertFalse(old.exists())
        self.assertEqual(original, new.read_bytes())
        old.parent.mkdir(parents=True)
        old.write_bytes(original+b"\n# personal notes\n")
        self.cli("upgrade")
        self.cli("uninstall")
        self.assertEqual(original+b"\n# personal notes\n", old.read_bytes())

    def test_previous_thin_entry_migrates_without_hiding_user_changes(self):
        run_git(self.p, "init", "-q")
        self.cli("init", "--agents", "codex")
        old, new = self.p/".codex"/ENTRY, self.p/".agents"/ENTRY
        old.parent.mkdir(parents=True)
        new.unlink()
        old.write_text("""---
name: fengchao-business-memory
description: Retrieve current rules, history, shared topics and change impacts. Record decisions and deliveries. Read .fengchao/skill/SKILL.md and follow it.
---

# FengChao Business Memory (thin entry)

本文件只是薄入口。请读取并遵循 `.fengchao/skill/SKILL.md`。
引擎命令为 `python3 .fengchao/skill/scripts/fengchao.py`。
""")
        run_git(self.p, "add", "-A")
        run_git(self.p, "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "before")
        self.cli("upgrade", "--agents", "pi")
        self.assertFalse(old.exists())
        self.assertIn("项目根目录", new.read_text())
        self.cli("check", "--strict")
        new.write_text(new.read_text()+"# personal\n")
        self.assertNotEqual(0, self.cli("check", "--strict", check=False).returncode)
        self.cli("upgrade")
        self.assertTrue(new.read_text().endswith("# personal\n"))

    def test_keep_foreign_shared_and_qoder_files_even_with_all(self):
        marker = self.p/"AGENTS.md"
        marker.write_bytes(b"# personal\r\n\r\nno final newline")
        (self.p/".claude").mkdir()
        (self.p/".claude/client-notes.md").write_text("personal")
        for path in (self.p/".agents"/ENTRY, self.p/".qoder"/ENTRY):
            path.parent.mkdir(parents=True)
            path.write_text("custom skill")
        before = tree_digest(self.p)
        self.cli("init", "--agents", "all")
        for key in SHARED | {"qoder"}:
            self.assertEqual("review", self.catalog()[key]["state"])
        self.cli("disable")
        self.cli("enable")
        self.cli("upgrade")
        self.cli("uninstall")
        self.memory.rename(self.root/"saved")
        self.assertEqual(before, tree_digest(self.p))

    def test_bad_names_and_redirected_paths_fail_before_writes(self):
        self.assertNotEqual(0, self.cli("init", "--agents", "", check=False).returncode)
        self.assertFalse(list(self.p.iterdir()))
        self.cli("init", "--agents", "cursor")
        (self.p/"mine").mkdir()
        (self.p/".agents").symlink_to(self.p/"mine", target_is_directory=True)
        before = tree_digest(self.root)
        for names in ("pi,invalid-app", "", " , ", "all", "qoder,pi"):
            result = self.cli("upgrade", "--agents", names, check=False)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, tree_digest(self.root))
        self.assertFalse(list((self.p/"mine").iterdir()))

    def test_portable_packages_are_self_contained_and_exclude_user_data(self):
        self.cli("init", "--agents", "kimi,claude-app", "--project-name", "SECRET_PROJECT")
        self.cli("conversation", "--title", "Private", "--summary", "SECRET_NOTE")
        (self.p/".fengchao/skill/references/custom.md").write_text("SECRET_ATTACHMENT")
        before = tree_digest(self.p)
        for client, key in (("claude", "claude-app"), ("kimi", "kimi")):
            path = self.root/(client+".zip")
            self.cli("export-client", client, "--out", str(path))
            with zipfile.ZipFile(path) as z:
                self.assertEqual(["fengchao-business-memory/SKILL.md"], z.namelist())
                data = z.read(z.namelist()[0])
            self.assertEqual((ROOT/"adapters"/key/"SKILL.md").read_bytes(), data)
            self.assertNotIn(b"SECRET", data)
            self.assertIn(client.title(), data.decode())
            self.assertIn("待写回草稿", data.decode())
            self.assertIn("FENGWANG.md", data.decode())
            self.assertTrue(self.catalog()[key]["download"].endswith(f"fengchao-{client}-v{fc.__version__}.zip"))
            md = self.root/(client+".md")
            self.cli("export-client", client, "--out", str(md))
            self.assertEqual(data, md.read_bytes())
            md.write_text("keep")
            self.assertNotEqual(0, self.cli("export-client", client, "--out", str(md), check=False).returncode)
            self.assertEqual("keep", md.read_text())
        self.assertEqual(before, tree_digest(self.p))
