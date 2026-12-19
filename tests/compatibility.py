"""用旧交付目录制造存量项目，验证只读接入、升级和工具回退。"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from distribution import SOURCE, files


def exercise(previous, en=False):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        memory = project/"notes"

        def run(old, *args):
            script = (previous if old else SOURCE)/"scripts/fengchao.py"
            result = subprocess.run([sys.executable, "-B", str(script), *args], cwd=project,
                                    capture_output=True, text=True,
                                    env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
            assert result.returncode == 0, (result.stdout, result.stderr, args)
            return result.stdout

        assert "0.3.0" in run(True, "--version")
        run(True, "init", "--project-name", "Legacy", "--language", "en" if en else "zh-CN",
            "--memory-root", "notes", "--agents", "claude,codex,cursor,opencode,agents")
        run(True, "maintain", "--title", "旧任务", "--summary", "跨区结算",
            "--domain", "desk", "--implementation", "手册定稿", "--scenario", "跨区",
            "--rule-name", "结算规则", "--business-change", "按合同签订地开票")
        run(True, "conversation", "--title", "约定", "--summary", "运营确认",
            "--confirmed-fact", "发票终端=Desk-1", "--rejected", "禁止重复开票")
        run(True, "archive", "--before", "2099-01-01")
        before = files(memory)
        original = {k: v for k, v in files(project).items() if not k.startswith("notes/")}
        for term in ("结算规则", "发票终端", "禁止重复开票"):
            first = json.loads(run(False, "fengwang", "--query", term, "--format", "json"))["results"][0]
            assert first["state"] == ("rejected" if term.startswith("禁止") else "current"), first
            assert (memory/first["source"]).is_file()
        run(False, "check")
        run(False, "upgrade")
        assert before == files(memory)
        assert json.loads((project/"opencode.json").read_text())["instructions"] == ["AGENTS.md", "notes/FENGWANG.md"]
        index = json.loads(run(False, "compact", "--reindex", "--format", "json"))
        applied = json.loads(run(False, "compact", "--reindex", "--apply", "--format", "json"))
        assert applied["changes"] == index["changes"] and applied["backup"]
        run(False, "compact", "--restore", applied["backup"], "--apply")
        assert before == files(memory)
        run(False, "maintain", "--title", "新任务", "--summary", "合规要求",
            "--domain", "desk", "--implementation", "修订手册", "--scenario", "跨区",
            "--rule-name", "结算规则", "--change-kind", "modified", "--business-change", "按交付地开票",
            "--evidence", "复核单", "--validation", "两份样例", "--impact-check", "确认开票队列")
        run(False, "check")
        after = files(memory)
        run(False, "disable")
        # 仅在这个一次性副本恢复原工具与宿主文件。保留完整的新版本记忆。
        shutil.rmtree(project/".fengchao")
        for key, content in original.items():
            path = project/key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        assert original == {k:v for k,v in files(project).items() if not k.startswith("notes/")}
        run(True, "check")
        hits = json.loads(run(True, "fengwang", "--query", "结算规则", "--format", "json"))["results"]
        assert any("domain-desk.md" in row["target"] and "按交付地开票" in
                   (memory/row["target"]).read_text() for row in hits), hits
        assert after == files(memory)
        print("OK", "en" if en else "zh", len(before), "legacy files,", len(after), "after new delivery")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("old_skill", type=Path)
    flags = parser.parse_args()
    for lang in (False, True):
        exercise(flags.old_skill.resolve(), lang)
