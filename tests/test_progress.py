"""工作记忆验收。每个写入和接手查询在独立进程中执行，项目只建在临时目录。"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

try:
    from test_v04 import CLI, Project, fc, run_git, tree_digest
except ImportError:
    from .test_v04 import CLI, Project, fc, run_git, tree_digest


class Work(Project):
    def setUp(self):
        super().setUp()
        self.page = self.memory/"progress.md"
        self.folder = self.memory/"progress-log"
        self.directory = self.folder/"OPEN.md"

    def start(self, key="weekly-18", *args):
        return self.doc("progress", "start", "--id", key, "--title", "周刊 "+key, "--topic", "周刊",
                        "--domain", "press", "--goal", "核对图文授权后排期", "--summary", "校对完成",
                        *args)["progress"]["event_id"]

    def change(self, key, ref, summary, *args, action="update"):
        return self.doc("progress", action, "--id", key, "--expect", ref, "--summary", summary,
                        *args)["progress"]["event_id"]

    def fail_clean(self, code, *args):
        before = tree_digest(self.p)
        response = self.runfc(*args, check=False)
        self.assertEqual(1, response.returncode, response)
        self.assertIn(code, response.stdout + response.stderr)
        self.assertNotIn("Traceback", response.stderr)
        self.assertEqual(before, tree_digest(self.p))

    def test_window_and_old_decision_survive_a_newer_parallel_series(self):
        a = self.start("weekly-17", "--state", "blocked", "--blocker", "缺回执",
                       "--constraint", "禁止外发", "--decision", "只用原图", "--reason", "授权范围有限")
        b = self.start("weekly-18", "--constraint", "保留页脚")
        for i in range(12):
            extra = ("--decision", "版式"+str(i), "--reason", "印刷要求") if i < 2 else ()
            b = self.change("weekly-18", b, "校样"+str(i), *extra)
        before = tree_digest(self.p)
        log = self.doc("progress", "log")
        self.assertEqual([f"校样{i}" for i in range(11, 1, -1)], [r["description"] for r in log["results"]])
        self.assertNotIn("校样0", self.page.read_text())
        self.assertIn("weekly-17", self.directory.read_text())
        self.assertIn("weekly-18", self.directory.read_text())
        self.assertIn("校样0", self.doc("progress", "log", "--limit", "14", "--budget", "24000")
                      ["results"][-3]["description"])
        decisions = self.ask("最近作过哪些决定？")
        self.assertEqual(["版式1", "版式0", "只用原图"], [r["decision"] for r in decisions])
        current, older = self.ask("继续上次的工作")
        self.assertEqual(("weekly-18", b, "保留页脚", "版式1", "印刷要求"),
                         tuple(current[k] for k in ("work_id", "event_id", "constraint", "decision", "reason")))
        self.assertEqual("blocked", older["state"])
        item = self.ask("上次做到哪了？", "--work-id", "weekly-17")[0]
        self.assertEqual((a, "禁止外发", "缺回执"), (item["event_id"], item["constraint"], item["blocker"]))
        self.assertEqual(14, self.doc("status")["progress"]["events"])
        self.runfc("check")
        self.assertEqual(before, tree_digest(self.p))
        self.assertFalse((self.memory/"hotspots.md").exists())
        self.assertFalse(list(self.changes.glob("20*.md")))

    def test_handoff_step_separate_from_verification_close_and_reopen(self):
        ref = self.start("item", "--confirmed-next", "核对授权", "--next", "建议排期")
        row = self.ask("当前在干啥？")[0]
        self.assertEqual(("核对授权", "建议排期"), (row["confirmed_next"], row["next"]))
        self.fail_clean("progress_conflict", "progress", "done", "--id", "item", "--expect", ref,
                        "--summary", "已复核", "--validation", "有回执")
        self.runfc("hotspot", "--topic", "周刊", "--domain", "press", "--done", "--no-heat")
        self.assertEqual("active", self.ask("继续")[0]["state"])
        self.assertNotIn("confirmed_next", self.ask("继续")[0])
        ref = self.change("item", ref, "已排期", "--state", "verifying")
        self.fail_clean("invalid_memory_input", "progress", "done", "--id", "item", "--expect", ref,
                        "--summary", "已完成")
        ref = self.change("item", ref, "已验收", "--validation", "已核对回执", action="done")
        closed = self.doc("fengwang", "--query", "继续")
        self.assertIn("no_current_work", str(closed["diagnostics"]))
        self.assertNotIn("next", closed["results"][0])
        self.assertTrue(closed["results"][0]["historical"])
        self.assertNotIn("item", self.directory.read_text())
        self.fail_clean("progress_conflict", "progress", "update", "--id", "item", "--expect", ref,
                        "--summary", "误重开")
        ref = self.change("item", ref, "用户要求重排", action="reopen")
        self.assertEqual("active", self.ask("resume")[0]["state"])
        self.change("item", ref, "取消本期", action="cancel")
        self.assertEqual("cancelled", self.ask("继续")[0]["state"])
        self.runfc("check")

    def test_long_decision_window_and_last_validation_time(self):
        ref = self.start("A", "--validation", "核对单号")
        verified = self.ask("继续")[0]["validated_at"]
        for i in range(11):
            ref = self.change("A", ref, f"第{i}次"+"详细说明"*20, "--decision", f"选{i}号"+"确认"*40,
                              "--reason", "仅供核对"*30)
        for fmt in ("text", "json"):
            result = self.runfc("fengwang", "--query", "最近十次决策", "--format", fmt).stdout
            self.assertLessEqual(len(result.encode()), 4096)
            self.assertEqual(10, result.count("progress-log/"))
            self.assertIn("选10号", result)
            self.assertNotIn("选0号", result)
        self.assertEqual(verified, self.ask("继续")[0]["validated_at"])
        self.fail_clean("invalid_memory_input", "progress", "done", "--id", "A", "--expect", ref,
                        "--summary", "拟验收", "--validation", "待验证")
        self.runfc("check")

    def test_cold_read_legacy_and_parallel_ambiguous_match(self):
        before = tree_digest(self.p)
        self.assertEqual([], self.ask("继续"))
        self.assertEqual(before, tree_digest(self.p))
        self.assertFalse(self.page.exists() or self.folder.exists())
        self.runfc("plan", "--title", "计划", "--goal", "准备", "--plan", "先核对")
        self.assertTrue(self.ask("继续")[0]["historical"])
        self.runfc("hotspot", "--domain", "press", "--topic", "周刊", "--next", "核对")
        self.assertEqual("handoff", self.ask("下一步")[0]["type"])
        self.start("A")
        self.assertEqual("核对", self.ask("继续")[0]["confirmed_next"])
        self.start("B")
        rows = self.doc("fengwang", "--query", "继续")
        self.assertIn("ambiguous_match", str(rows["diagnostics"]))
        self.assertEqual(3, len(rows["results"]))
        self.assertEqual(1, sum(r["type"] == "handoff" for r in rows["results"]))
        self.assertTrue(all("confirmed_next" not in r for r in rows["results"]))
        self.assertEqual(["B"], [r["work_id"] for r in self.ask("继续", "--work-id", "B")])
        self.assertEqual(["A"], [r["work_id"] for r in self.ask("继续 A")])
        self.assertEqual(["B"], [r["work_id"] for r in self.ask("周刊 B 的进度如何？")])
        self.assertEqual([], self.ask("继续", "--domain", "other"))
        self.assertEqual([], self.doc("progress", "--id", "unknown")["results"])

    def test_explicit_intents_read_budget_and_no_heat(self):
        self.rule("订单当前状态", "核对最后一笔回执")
        self.start("A", "--state", "waiting", "--blocker", "等授权", "--constraint", "仅供内审")
        before = tree_digest(self.p)
        for query in ("继续", "现在在干啥？", "上次做到哪了", "忙到哪一步了", "为什么卡住了",
                      "继续上次的工作", "current progress", "Where did we leave off?"):
            self.assertEqual("waiting", self.ask(query)[0]["state"], query)
        self.assertEqual("current", self.ask("订单当前状态如何判定")[0]["state"])
        for intent in ("history", "change"):
            self.assertFalse(any(r["type"] == "progress" for r in self.ask("继续", "--intent", intent)))
        for budget in (2, 64, 256, 530, 4096):
            for fmt in ("text", "json"):
                data = self.runfc("progress", "--format", fmt, "--budget", str(budget)).stdout
                self.assertLessEqual(len(data.encode()), budget)
                if fmt == "json":
                    self.assertIsInstance(json.loads(data), dict)
        self.assertEqual(before, tree_digest(self.p))

    def test_concurrent_agents_stale_token_retry_and_correction(self):
        ref = self.start("A", "--constraint", "不外发")
        calls = [[sys.executable, "-B", str(CLI), "progress", "update", "--id", "A", "--expect", ref,
                  "--summary", label, "--format", "json"] for label in ("甲", "乙")]
        children = [subprocess.Popen(argv, cwd=self.p, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for argv in calls]
        answers = [child.communicate() for child in children]
        codes = [child.returncode for child in children]
        self.assertEqual([0, 1], sorted(codes), answers)
        winner, loser = codes.index(0), codes.index(1)
        self.assertNotIn(b"Traceback", answers[loser][1])
        ref2 = json.loads(answers[winner][0])["progress"]["event_id"]
        before = tree_digest(self.p)
        self.assertTrue(json.loads(self.runfc(*calls[winner][3:]).stdout)["unchanged"])
        self.assertEqual(before, tree_digest(self.p))
        self.fail_clean("progress_conflict", *calls[loser][3:])
        self.change("A", ref2, "收到外发书面授权", "--kind", "correction", "--clear-constraint")
        self.assertNotIn("constraint", self.ask("继续")[0])
        self.assertEqual(3, len(self.ask("最近进展")))
        self.runfc("check")

    def test_linked_record_atomic_and_duplicate_safe(self):
        plan = ("plan", "--title", "封面", "--goal", "更清晰", "--plan", "换图", "--work-id", "a")
        self.runfc(*plan)
        first = self.ask("继续")[0]
        self.assertEqual("review", first["state"])
        path = first["sources"][0]
        self.runfc(*plan)
        self.assertEqual(1, len(list((self.memory/"plan-records").glob("20*.md"))))
        self.runfc("plan-status", path, "--status", "approved", "--work-id", "a", "--expect", first["event_id"])
        approved = self.ask("继续")[0]
        self.assertEqual("review", approved["state"])
        start = self.change("a", approved["event_id"], "开始校对", "--state", "active")
        msg = ("conversation", "--title", "图样", "--summary", "使用自有插图", "--work-id", "a",
               "--expect", start, "--work-decision", "用插画", "--work-reason", "作者已授权")
        ref = self.doc(*msg)["progress"]["event_id"]
        self.assertTrue(self.doc(*msg)["unchanged"])
        self.assertEqual("用插画", self.ask("最近十次决策")[0]["decision"])
        delivery = ("maintain", "--title", "封面交付", "--implementation", "改版",
                    "--summary", "新刊排版", "--work-state", "done", "--work-id", "a")
        self.fail_clean("progress_conflict", *delivery, "--expect", start, "--validation", "校验完成")
        self.fail_clean("invalid_memory_input", *delivery, "--expect", ref)
        call = (*delivery, "--expect", ref, "--validation", "授权与版面一致")
        record = self.doc(*call)
        self.assertEqual("done", record["progress"]["state"])
        self.assertTrue(self.doc(*call)["unchanged"])
        self.assertEqual(1, len(list(self.changes.glob("20*.md"))))
        self.assertEqual(5, len(self.doc("progress", "log")["results"]))
        old = tree_digest(self.folder)
        self.runfc("archive", "--before", "2099-12-01")
        self.assertEqual(old, tree_digest(self.folder))
        for name in self.ask("继续")[0]["sources"]:
            self.assertIn("/archive/", name)
            self.assertTrue((self.p/name).is_file())
        self.runfc("check")

    def test_no_progress_receipt_for_real_edits_and_branch_or_artifact_drift(self):
        run_git(self.p, "init", "-q")
        run_git(self.p, "add", ".")
        run_git(self.p, "-c", "user.name=sample", "-c", "user.email=a@example.org", "commit", "-qm", "start")
        source = self.p/"sample.txt"
        source.write_text("first")
        self.start("A", "--source", "sample.txt", "--state", "verifying")
        self.assertEqual("uncovered", self.doc("status")["delivery"]["state"])
        self.fail_clean("missing_changelog_for_changes", "check", "--strict")
        self.assertNotIn("review_required", self.ask("继续")[0])
        run_git(self.p, "checkout", "-qb", "other-work")
        self.assertIn("分支", self.runfc("progress").stdout)
        source.write_text("second")
        self.assertTrue(self.ask("继续")[0]["review_required"])
        self.assertIn("内容有变", self.runfc("doctor").stdout)
        source.unlink()
        self.assertIn("progress_review", self.runfc("check").stdout)

    def test_sources_rebuild_in_stable_order_and_refresh_only_delivered_files(self):
        for name in ("z.py", "a.py"):
            (self.p/name).write_text("one")
        ref = self.start("A", "--source", "z.py", "--source", "a.py")
        self.runfc("check")
        (self.p/"z.py").write_text("two")
        self.lite("--work-id", "A", "--expect", ref, "--changed-file", "z.py")
        self.assertNotIn("review_required", self.ask("继续")[0])
        self.assertNotIn("progress_", self.runfc("check").stdout)
        self.assertNotIn("progress.md", self.runfc("compact", "--reindex").stdout)
        (self.p/"a.py").write_text("unrelated")
        self.assertTrue(self.ask("继续")[0]["review_required"])

    def test_offline_divergence_does_not_choose_a_winner(self):
        ref = self.start("A")
        self.change("A", ref, "现场甲")
        month = next(self.folder.glob("20*.md"))
        a = month.read_bytes()
        # 两份日志的格式、编号和前一版都有效，但最后一次更新的内容不同。
        config = fc.load_config(self.p)
        journal = fc.WorkJournal(fc.resolve_layout(self.p, config), config).load()
        head = journal.head("A")
        other = dict(head, summary="现场乙")
        other["event_id"] = fc.work_ref(other)
        month.write_bytes(a.replace(fc.work_block(head).encode(), fc.work_block(other).encode()))
        self.fail_clean("progress_conflict", "progress")
        self.fail_clean("progress_conflict", "compact", "--reindex", "--apply")
        self.fail_clean("progress_conflict", "check")

    def test_killed_during_linked_delivery_restores_journal_and_handoff(self):
        ref = self.start("A", "--confirmed-next", "复核")
        before = tree_digest(self.memory)
        # 真实进程在替换入口文件前退出，此时交付记录、待办和月日志已经写入。
        child = """
import os, sys
sys.path.insert(0, sys.argv[1])
import fengchao as fc
def stop(event, args):
    if event == "os.rename" and str(args[1]).endswith("/progress.md"):
        os._exit(93)
sys.addaudithook(stop)
sys.exit(fc.main(["maintain", "--title", "Cover", "--summary", "Approved", "--implementation", "Proof",
                  "--validation", "Signed", "--work-id", "A", "--expect", sys.argv[2],
                  "--work-state", "done", "--clear-confirmed"]))
"""
        crash = subprocess.run([sys.executable, "-B", "-c", child, str(CLI.parent), ref], cwd=self.p)
        self.assertEqual(93, crash.returncode)
        self.assertNotEqual(before, tree_digest(self.memory))
        self.fail_clean("recovery_required", "progress")
        recovery = self.doc("compact", "--recover")["restore"]
        self.assertIn("fengchao/handoff.md", recovery)
        self.assertTrue(any("progress-log/" in path for path in recovery))
        self.assertTrue(any("/changelog/" in path for path in recovery))
        self.runfc("compact", "--recover", "--apply")
        self.assertEqual(before, tree_digest(self.memory))
        self.assertEqual("复核", self.ask("继续")[0]["confirmed_next"])
        self.runfc("check")

    def test_reindex_preview_apply_restore_and_protect_history(self):
        self.start("A")
        original = self.page.read_bytes()
        journal = next(self.folder.glob("20*.md"))
        saved = journal.read_bytes()
        self.page.unlink()
        self.directory.write_text(self.directory.read_text()+"extra\n")
        self.fail_clean("progress_index", "progress")
        self.fail_clean("progress_index", "check")
        before = tree_digest(self.memory)
        preview = self.doc("compact", "--reindex")
        self.assertEqual(before, tree_digest(self.memory))
        applied = self.doc("compact", "--reindex", "--apply")
        self.assertEqual(preview["changes"], applied["changes"])
        self.assertEqual(original, self.page.read_bytes())
        self.assertEqual(saved, journal.read_bytes())
        self.runfc("check")
        self.runfc("compact", "--restore", applied["backup"], "--apply")
        self.assertEqual(before, tree_digest(self.memory))
        self.runfc("compact", "--reindex", "--apply")
        journal.write_bytes(saved + saved)
        self.fail_clean("progress_conflict", "compact", "--reindex", "--apply")
        self.fail_clean("progress_conflict", "progress")
        self.fail_clean("progress_conflict", "check")
        journal.write_bytes(saved)
        (self.folder/"unsynced copy.md").write_bytes(saved)
        self.fail_clean("progress_conflict", "progress")

    def test_reject_unsafe_fields_sources_and_custom_files(self):
        start = ("progress", "start", "--id", "item", "--title", "测试", "--goal", "验证", "--summary", "开始")
        for extra in (("--id", "../a"), ("--state", "waiting"), ("--decision", "无理由"),
                      ("--title", "多\n行"), ("--summary", "嵌入链接 [记录](wrong)")):
            self.fail_clean("invalid_memory_input", *start, *extra)
        for name in ("../other", ".fengchao/config.yaml", "missing"):
            self.fail_clean("invalid_source", *start, "--source", name)
        self.page.write_text("用户自建，不可替换")
        self.fail_clean("unsafe_managed_block", *start)
        self.runfc("check")
        self.runfc("hotspot", "--topic", "旧事", "--next", "保留")
        self.assertEqual("保留", self.ask("继续")[0]["description"])
        self.assertEqual("用户自建，不可替换", self.page.read_text())
        self.page.unlink()
        self.folder.symlink_to(self.ctx)
        self.fail_clean("invalid_source", *start)
        self.folder.unlink()
        self.page.symlink_to(self.index)
        self.fail_clean("invalid_source", *start)
        self.page.unlink()
        self.runfc("disable")
        self.fail_clean("invalid_memory_input", *start)
        self.fail_clean("invalid_memory_input", "plan", "--title", "a", "--goal", "b", "--plan", "c",
                        "--work-id", "A")


class ColdStart(Project):
    init = ("--agents", "all", "--no-hooks", "--language", "en", "--memory-root", "project notes")

    def test_ten_year_archive_resume_opens_one_month_and_preserves_english_memory(self):
        root = self.p/"project notes"
        self.runfc("progress", "start", "--id", "weekly", "--title", "Cover", "--goal", "Verify artwork",
                   "--summary", "Draft ready", "--constraint", "Do not publish")
        config = fc.load_config(self.p)
        layout = fc.resolve_layout(self.p, config)
        work = fc.WorkJournal(layout, config).load()
        event = work.head("weekly")
        # 用固定时间生成 120 份有效月份，保留同一事项的完整版本链。
        for path in (root/"progress-log").glob("*.md"):
            path.unlink()
        (root/"progress.md").unlink()
        journal = fc.WorkJournal(layout, config).load()
        ref = ""
        first = ""
        for i in range(120):
            date = dt.datetime(2000+i//12, 1+i%12, 1, tzinfo=dt.timezone.utc)
            event = dict(event, seq=i+1, updated=date.isoformat(), previous=ref,
                         kind="progress" if i else "decision", summary=f"Issue {i+1}",
                         decision="Use original artwork", reason="Rights", decision_at=first)
            ref = event["event_id"] = fc.work_ref(event)
            first = first or ref
            journal.save(event)
        child = """
import sys
sys.path.insert(0, sys.argv[1])
import fengchao
def opened(name, args):
    if name == 'open' and '/progress-log/' in str(args[0]):
        print(args[0], file=sys.stderr)
sys.addaudithook(opened)
sys.exit(fengchao.main(['fengwang', '--query', 'continue', '--format', 'json']))
"""
        before = tree_digest(root)
        result = subprocess.run([sys.executable, "-B", "-c", child, str(CLI.parent)], cwd=self.p,
                                text=True, capture_output=True, check=True)
        months = {Path(s).stem for s in result.stderr.splitlines() if Path(s).name != "OPEN.md"}
        self.assertEqual({"2009-12"}, months)
        data = json.loads(result.stdout)
        self.assertEqual("Issue 120", data["results"][0]["description"])
        self.assertTrue(data["results"][0]["review_required"])
        decisions = subprocess.run([sys.executable, "-B", "-c", child.replace("'continue'", "'recent decisions'"),
                                    str(CLI.parent)], cwd=self.p, text=True, capture_output=True, check=True)
        months = {Path(s).stem for s in decisions.stderr.splitlines() if Path(s).name != "OPEN.md"}
        self.assertEqual({"2000-01"}, months)
        self.assertEqual("Use original artwork", json.loads(decisions.stdout)["results"][0]["decision"])
        self.assertIn("progress_review", str(self.doc("doctor")))
        self.assertIn("Current work", (root/"progress.md").read_text())
        self.assertEqual(10, len(self.doc("progress", "log")["results"]))
        history = self.doc("progress", "log", "--id", "weekly", "--limit", "120", "--budget", "200000")
        self.assertEqual(120, len(history["results"]))
        self.assertEqual("Issue 1", history["results"][-1]["description"])
        self.runfc("upgrade")
        self.runfc("check")
        self.runfc("uninstall")
        self.assertEqual(before, tree_digest(root))
