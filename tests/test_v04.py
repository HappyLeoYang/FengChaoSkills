"""v0.4.0 从真实命令进出。所有试验和故障都限制在一次性项目里。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from test_fengchao_cli import ROOT, CLI, fengchao as fc, run_cli, run_git, tree_digest
except ImportError:
    from .test_fengchao_cli import ROOT, CLI, fengchao as fc, run_cli, run_git, tree_digest


class Project(unittest.TestCase):
    init = ("--memory-only",)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="业务 交接 ")
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve()
        self.memory = self.p / "fengchao"
        self.ctx = self.memory / "business-context"
        self.changes = self.memory / "changelog"
        self.tasks = self.memory / "task-records"
        self.dialog = self.memory / "conversation-records"
        self.index = self.memory / "memory-map.md"
        if self.init:
            self.runfc("init", *self.init)

    def runfc(self, *args, **kwargs):
        return run_cli(self.p, *args, **kwargs)

    def doc(self, *args, **kwargs):
        return json.loads(self.runfc(*args, "--format", "json", **kwargs).stdout)

    def ask(self, question, *args):
        return self.doc("fengwang", "--query", question, *args)["results"]

    def fact(self, key, value, *extra, **kwargs):
        return self.runfc("conversation", "--title", "确认口径", "--summary", "统一办理办法",
                          "--confirmed-fact", key+"="+value, *extra, **kwargs)

    def rule(self, key, value, *extra, kind="added", domain="desk", **kwargs):
        return self.runfc("maintain", "--title", key+"方案", "--summary", "保证交接后可复查",
                          "--business-change", value, "--rule-name", key, "--domain", domain,
                          "--change-kind", kind, "--implementation", "修订手册",
                          "--evidence", "定稿页", "--validation", "对照样例复核", "--scenario", "收到申请后",
                          *extra, **kwargs)

    def lite(self, *extra, **kwargs):
        return self.runfc("maintain", "--title", "交稿", "--summary", "修复展示",
                          "--implementation", "已提交排版", *extra, **kwargs)


class Continuity(Project):
    def test_decade_no_git_no_index_changes_rules_exceptions_and_history(self):
        self.rule("订单计费", "按次计费", "--effective", "2014-01-01")
        self.rule("订单计费", "按月计费", "--effective", "2020-01-01", kind="modified")
        self.rule("订单计费历史例外", "保留按次方案", "--effective", "2020-01-01",
                  "--scope", "2019年前签约", "--alias", "老客协议")
        self.fact("稿酬", "百元每篇", "--effective", "2015-01-01")
        self.fact("稿酬", "按字算", "--effective", "2018-01-01")
        self.fact("稿酬", "按千字计算", "--effective", "2018-01-01", "--correction")
        self.runfc("conversation", "--title", "停止栏目", "--summary", "栏目结束",
                   "--retire-fact", "稿酬", "--effective", "2024-02-29")
        self.runfc("archive", "--before", "2099-01-01")
        self.runfc("check")
        for index in (self.index, self.memory/"hotspots.md", self.dialog/"lookup.md", self.ctx/"CONTEXT-INDEX.md"):
            index.unlink()
        self.assertFalse((self.p/".git").exists())
        before = tree_digest(self.p)
        self.assertEqual(self.ask("订单计费", "--as-of", "2016-02-01")[0]["description"], "按次计费")
        self.assertEqual(self.ask("订单计费")[0]["description"], "按月计费")
        self.assertEqual(self.ask("老客协议")[0]["scope"], "2019年前签约")
        self.assertEqual(self.ask("稿酬", "--as-of", "2017-01-01")[0]["description"], "百元每篇")
        self.assertEqual(self.ask("稿酬", "--as-of", "2023-01-01")[0]["description"], "按千字计算")
        self.assertEqual(self.ask("稿酬", "--as-of", "2024-02-29")[0]["state"], "retired")
        self.assertEqual(self.ask("稿酬", "--as-of", "2000-01-01"), [])
        self.assertEqual(self.ask("百元每篇")[0]["state"], "superseded")
        prior = self.ask("订单计费", "--intent", "history")[0]
        self.assertIn("archive/", prior["source"])
        self.assertIn("按次计费", (self.memory/prior["source"]).read_text())
        self.assertEqual(before, tree_digest(self.p))
        self.runfc("compact", "--reindex", "--apply")
        self.runfc("check")
        self.assertEqual([], self.doc("compact", "--reindex")["changes"])

    def test_fact_domain_changes_follow_effective_day_and_retired_aliases(self):
        self.fact("受理入口", "历史窗口", "--effective", "2015-01-01", "--domain", "first", "--alias", "蓝柜台")
        self.fact("受理入口", "新大厅", "--effective", "2020-02-10", "--domain", "next")
        self.assertEqual("历史窗口", self.ask("受理入口", "--as-of", "2016-04-04",
                                          "--domain", "first")[0]["description"])
        self.assertEqual([], self.ask("受理入口", "--as-of", "2020-02-10", "--domain", "first"))
        self.assertEqual("superseded", self.ask("历史窗口", "--domain", "first")[0]["state"])
        self.runfc("conversation", "--title", "关闭窗口", "--summary", "停止线下办理",
                   "--retire-fact", "受理入口", "--effective", "2022-03-01")
        self.assertEqual("retired", self.ask("蓝柜台", "--as-of", "2023-01-01")[0]["state"])
        self.assertEqual("retired", self.ask("蓝柜台", "--domain", "next")[0]["state"])
        self.assertEqual("retired", self.ask("新大厅", "--domain", "next")[0]["state"])
        self.rule("签核制度", "每周核验", "--alias", "紫色卡片", "--effective", "2017-04-30")
        self.rule("签核制度", "业务关闭", "--effective", "2018-01-01", kind="removed")
        self.runfc("archive", "--before", "2099-01-01")
        self.assertEqual("retired", self.ask("紫色卡片")[0]["state"])
        self.assertEqual("retired", self.ask("紫色卡片", "--as-of", "2020-01-01")[0]["state"])
        self.assertEqual("每周核验", self.ask("紫色卡片", "--as-of", "2017-06-01")[0]["description"])

    def test_current_fact_ids_are_entry_specific_and_retirement_has_evidence(self):
        self.fact("订单送审入口", "POST /oldSubmit", "--domain", "order")
        self.fact("订单导出入口", "GET /exportOrder", "--domain", "order")
        self.fact("订单送审入口", "POST /newSubmit")
        self.assertEqual(self.ask("newSubmit", "--domain", "order")[0]["name"], "订单送审入口")
        self.assertEqual(self.ask("oldSubmit")[0]["state"], "superseded")
        self.assertEqual(self.ask("exportOrder")[0]["name"], "订单导出入口")
        self.runfc("conversation", "--title", "下线", "--summary", "已终止",
                   "--domain", "order", "--retire-fact", "订单送审入口")
        rows = self.ask("newSubmit")
        self.assertEqual("retired", rows[0]["state"])
        self.assertIn("POST /newSubmit", (self.memory/rows[0]["source"]).read_text())
        retired = [r for r in self.ask("订单送审入口") if r["state"] == "retired"]
        self.assertEqual(1, len(retired))
        self.assertEqual("POST /newSubmit", retired[0]["description"])
        self.fact("订单送审入口", "POST /v3", "--domain", "order")
        self.assertEqual("POST /v3", self.ask("订单送审入口")[0]["description"])
        fact_line = next(x for x in self.index.read_text().splitlines() if x.startswith("| fact |"))
        self.assertNotIn("oldSubmit", fact_line)
        self.assertNotIn("newSubmit", fact_line)
        self.assertIn("exportOrder", fact_line)

    def test_change_direct_checks_anchors_risk_and_explicit_decision_reversal(self):
        self.fact("换图位置", "附件版本历史", "--domain", "draw")
        self.rule("销售换图", "新建版本", "--impact-check", "检查审批是否重启",
                  "--impact-check", "验证下游用图", domain="draw")
        registry = self.ctx/"debt-registry.md"
        registry.write_text(registry.read_text()+"| 1 | draw | 冻结 | 风险提醒 | [证据](project-facts.md) |\n")
        self.runfc("conversation", "--domain", "draw", "--title", "销售换图", "--summary", "理由"*90,
                   "--rejected", "禁止覆盖已签核图纸")
        rejection = sorted(self.dialog.glob("20*.md"))[-1]
        rows = self.ask("销售换图", "--intent", "change")
        self.assertEqual(["检查审批是否重启", "验证下游用图"], rows[0]["checks"])
        self.assertTrue({"rejected", "risk", "related"} <= {r["state"] for r in rows})
        self.assertIn("换图位置", (self.ctx/"domains/domain-draw.md").read_text())
        self.assertIn("验证下游用图", (self.ctx/"impact-matrix.md").read_text())
        self.runfc("conversation", "--title", "讨论", "--summary", "可以考虑覆盖图纸")
        self.assertEqual("rejected", self.ask("覆盖已签核图纸")[0]["state"])
        self.runfc("conversation", "--title", "确认撤销", "--summary", "用户明确确认限制已撤销",
                   "--supersedes", rejection.name)
        self.runfc("archive", "--before", "2099-01-01")
        self.runfc("compact")
        self.runfc("check")
        rows = self.ask("覆盖已签核图纸")
        self.assertIn("superseded", {r["state"] for r in rows})
        self.assertNotIn("rejected", {r["state"] for r in rows})
        self.rule("销售换图", "改为替换", domain="draw", kind="modified")
        self.assertNotIn("验证下游用图", (self.ctx/"impact-matrix.md").read_text())
        self.assertEqual("impact", self.ask("销售换图", "--intent", "change")[0]["verify"])
        self.rule("销售换图", "取消", domain="draw", kind="removed")
        self.assertEqual("retired", self.ask("销售换图")[0]["state"])

    def test_two_domains_ambiguous_even_with_heat(self):
        self.rule("客户复审", "需要部门主管", domain="north")
        self.rule("客户复审", "只需组长", domain="south")
        self.runfc("hotspot", "--domain", "south", "--topic", "客户复审", "--event", "followup")
        reply = self.doc("fengwang", "--query", "客户复审")
        self.assertIn("ambiguous_match", str(reply["diagnostics"]))
        self.assertTrue(all(r["state"] == "ambiguous" for r in reply["results"]))
        self.assertEqual("需要部门主管", self.ask("客户复审", "--domain", "north")[0]["description"])

    def test_non_code_plan_confirmation_delivery_and_handoff(self):
        self.runfc("plan", "--title", "档期调整", "--goal", "提升阅读", "--plan", "周一发布")
        self.assertEqual("proposed", self.ask("档期调整")[0]["state"])
        self.fact("首发档期", "周一早八点", "--domain", "press")
        self.runfc("hotspot", "--topic", "栏目甲", "--domain", "press", "--next", "核对校稿")
        self.assertEqual("核对校稿", self.ask("继续")[0]["description"])
        self.runfc("hotspot", "--topic", "签约", "--domain", "deals", "--next", "确认报价")
        self.assertIn("ambiguous_match", str(self.doc("fengwang", "--query", "继续我昨天的事")["diagnostics"]))
        self.assertFalse(list(self.changes.glob("20*.md")))
        self.lite("--evidence", "周一发布回执", "--validation", "已核对内容平台")
        self.runfc("hotspot", "--topic", "栏目甲", "--domain", "press", "--done")
        self.assertEqual("确认报价", self.ask("继续")[0]["description"])
        self.assertEqual("周一早八点", self.ask("首发档期")[0]["description"])
        self.assertEqual("unknown", self.doc("status")["delivery"]["state"])

    def test_utf8_budget_both_outputs_and_no_auto_heat(self):
        self.rule("价格", "含税报价"*450)
        prior = tree_digest(self.p)
        for budget in (64, 180, 256, 300, 450, 1200, 4096):
            for fmt in ("json", "text"):
                out = self.runfc("fengwang", "--query", "价格"+"问"*3000,
                                 "--budget", str(budget), "--format", fmt).stdout
                self.assertLessEqual(len(out.encode()), budget)
                if fmt == "json":
                    self.assertGreater(json.loads(out)["truncated"], 0)
        self.assertEqual(prior, tree_digest(self.p))


class Attention(Project):
    def test_decay_revival_and_cap_by_event(self):
        date = "2015-01-01"
        first = fc.HotTopic("sales", "报价", date).mentioned(date, "request")
        self.assertEqual(first, first.mentioned(date, "request"))
        self.assertEqual(first, first.mentioned("2015-01-02", "request"))
        often = first
        for i in range(10):
            often = often.mentioned(date, str(i))
        self.assertEqual(3, len(often.events))
        self.assertGreater(often.weight(date), first.weight(date))
        self.assertLess(often.weight("2016-01-01"), often.weight("2015-02-01"))
        self.assertGreater(often.mentioned("2016-01-01").weight("2016-01-01"), often.weight("2016-01-01"))

    def test_heat_no_identity_no_raw_events_focus_read_only_and_cold_alias(self):
        self.rule("选题报价", "甲级", "--no-heat")
        self.rule("商务报价", "乙级", "--no-heat")
        self.rule("罕见豁免", "特殊客户免收", "--alias", "冬季优惠", "--no-heat")
        self.runfc("hotspot", "--topic", "商务报价", "--domain", "desk", "--event", "never-store-raw")
        before = tree_digest(self.p)
        self.runfc("hotspot", "--topic", "商务报价", "--domain", "desk", "--event", "never-store-raw")
        self.assertNotIn("never-store-raw", (self.memory/"hotspots.md").read_text())
        self.assertEqual("商务报价", self.ask("报价")[0]["name"])
        self.assertEqual("选题报价", self.ask("报价", "--focus", "选题")[0]["name"])
        self.assertEqual("罕见豁免", self.ask("冬季优惠")[0]["name"])
        self.assertNotIn("heat", self.ask("报价", "--no-heat")[0])
        self.assertEqual([], self.doc("hotspot", "--domain", "absent")["topics"])
        self.assertEqual(before, tree_digest(self.p))
        (self.memory/"hotspots.md").unlink()
        self.assertEqual("罕见豁免", self.ask("冬季优惠")[0]["name"])
        self.assertEqual(2, len(self.ask("报价")))


class Quality(Project):
    def test_reindex_preview_backup_rollback_and_manual_notes(self):
        self.rule("交接", "双人复核")
        source = self.ctx/"CONTEXT-INDEX.md"
        self.index.write_text("\n".join(l for l in self.index.read_text().splitlines()
                                       if "domain-desk" not in l)+"\n")
        manual = "\n## 人工保留\n\n[自定义站点](https://example.org/)\n"
        source.write_text(source.read_text().split("<!-- FENGCHAO:domains:START")[0]+manual)
        self.index.write_text(self.index.read_text()+manual)
        before = tree_digest(self.memory)
        tasks = tree_digest(self.tasks)
        self.assertIn("index_gap", str(self.doc("doctor")))
        preview = self.doc("compact", "--reindex")
        self.assertTrue(preview["changes"])
        self.assertEqual(before, tree_digest(self.memory))
        applied = self.doc("compact", "--reindex", "--apply")
        self.assertEqual(preview["changes"], applied["changes"])
        self.assertEqual([], self.doc("compact", "--reindex")["changes"])
        self.assertNotIn("index_gap", str(self.doc("doctor")))
        self.assertEqual(tasks, tree_digest(self.tasks))
        self.assertIn(manual, source.read_text())
        self.runfc("compact", "--restore", applied["backup"])
        self.assertNotEqual(before, tree_digest(self.memory))
        self.runfc("compact", "--restore", applied["backup"], "--apply")
        self.assertEqual(before, tree_digest(self.memory))
        self.runfc("compact")
        self.assertIn(manual, self.index.read_text())
        backed = self.doc("compact", "--reindex", "--apply")
        source.write_text(source.read_text()+"人工变更\n")
        changed = tree_digest(self.memory)
        r = self.doc("compact", "--restore", backed["backup"], "--apply", check=False)
        self.assertIn("write_conflict", str(r))
        self.assertEqual(changed, tree_digest(self.memory))

    def test_conflict_and_wrong_same_type_source(self):
        self.rule("复核", "双人")
        self.rule("签字", "书面")
        path = self.ctx/"domains/domain-desk.md"
        first, second = sorted(self.tasks.glob("20*.md"))
        original = path.read_text()
        path.write_text(original.replace(first.name, second.name))
        self.assertIn("invalid_source", str(self.doc("check", check=False)))
        self.assertEqual("uncertain", self.ask("复核")[0]["state"])
        path.write_text(original.replace("规则：签字", "规则：复核"))
        self.assertIn("duplicate_current", str(self.doc("check", check=False)))
        self.assertNotIn("current", [r["state"] for r in self.ask("复核")])
        before = tree_digest(self.memory)
        self.assertNotEqual(0, self.rule("复核", "变更", kind="modified", check=False).returncode)
        self.assertEqual(before, tree_digest(self.memory))

    def test_diagnostics_show_quality_separate_from_structure(self):
        self.assertEqual([], self.doc("doctor")["diagnostics"])
        self.fact("发布手册", "missing.md", "--fact-kind", "file")
        self.runfc("maintain", "--title", "简略交接", "--summary", "业务流程",
                   "--business-change", "明示", "--rule-name", "发布前检查", "--implementation", "已做")
        coverage = self.ctx/"coverage.md"
        coverage.write_text(coverage.read_text()+
                            "| 发布 | 主编 | 定稿 | 已确认无 | 提交 | 发布 | [依据](project-facts.md) | verified |\n"
                            "| 归档 | ? | ? | ? | ? | ? | ? | pending |\n")
        matrix = self.ctx/"impact-matrix.md"
        matrix.write_text(matrix.read_text()+"| 换图 | 复审 |\n")
        before = tree_digest(self.p)
        doc = self.doc("doctor")
        self.assertEqual({"state": "partial", "declared": 2, "verified": 1}, doc["coverage"])
        self.assertTrue({"stale_anchor", "incomplete_coverage", "incomplete_evidence",
                         "missing_impact_source", "empty_context"} <= {d["code"] for d in doc["diagnostics"]})
        self.assertEqual("ok", self.doc("status")["check"])
        self.assertGreaterEqual(self.doc("status")["quality"]["warnings"], 5)
        self.assertEqual(before, tree_digest(self.p))

    def test_failed_sources_invalid_input_and_managed_markers_have_no_partial_writes(self):
        before = tree_digest(self.memory)
        self.assertNotEqual(0, self.lite("--with-task-record", "--from-plan", "missing", check=False).returncode)
        self.assertNotEqual(0, self.rule("审批", "有效", "--effective", "2099-12-01", check=False).returncode)
        self.assertNotEqual(0, self.fact("a|b", "c", check=False).returncode)
        self.assertNotEqual(0, self.runfc("hotspot", "--topic", "a", "--next", "q\ns", check=False).returncode)
        self.assertEqual(before, tree_digest(self.memory))
        nav = self.ctx/"CONTEXT-INDEX.md"
        nav.write_text(nav.read_text()+"\n<!-- FENGCHAO:domains:START -->\n")
        before = tree_digest(self.memory)
        self.assertIn("unsafe_managed_block", self.rule("无效", "禁止", check=False).stderr)
        self.assertEqual(before, tree_digest(self.memory))

    def test_concurrent_edits_and_interruption_recovery(self):
        tx = fc.MemoryEdit(fc.resolve_layout(self.p, fc.load_config(self.p)))
        old = self.index.read_bytes()
        tx.put(self.index, "first")
        self.index.write_text("人工编辑")
        with self.assertRaises(fc.MemoryProblem):
            tx.commit()
        self.assertEqual("人工编辑", self.index.read_text())
        self.index.write_bytes(old)
        # 真进程在第二次落盘前退出，对比重启后的 journal 及恢复前后内容。
        before = tree_digest(self.memory)
        child = r'''
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import fengchao as fc
root = Path.cwd()
class Interrupted(fc.MemoryEdit):
    def guard(self, path):
        super().guard(path)
        if (self.tmp/"pending/manifest.json").is_file() and path.name == "FENGWANG.md":
            os._exit(91)
tx = Interrupted(fc.resolve_layout(root, fc.load_config(root)))
tx.put(root/"fengchao/memory-map.md", "changed")
tx.put(root/"fengchao/FENGWANG.md", "also changed")
tx.commit()
'''
        crash = subprocess.run([sys.executable, "-B", "-c", child, str(CLI.parent)], cwd=self.p)
        self.assertEqual(91, crash.returncode)
        self.assertNotEqual(before, tree_digest(self.memory))
        self.assertIn("recovery_required", str(self.doc("check", check=False)))
        self.assertEqual(["fengchao/memory-map.md"], self.doc("compact", "--recover")["restore"])
        self.runfc("compact", "--recover", "--apply")
        self.assertEqual(before, tree_digest(self.memory))
        self.assertFalse((self.p/".fengchao/tmp/pending").exists())

    def test_fault_mid_batch_rolls_back_prior_file(self):
        class FailSecond(fc.MemoryEdit):
            def guard(self, path):
                super().guard(path)
                if (self.tmp/"pending/manifest.json").exists() and path.name == "FENGWANG.md":
                    if not hasattr(self, "failed"):
                        self.failed = True
                        raise OSError("deliberate fault")

        tx = FailSecond(fc.resolve_layout(self.p, fc.load_config(self.p)))
        before = tree_digest(self.memory)
        tx.put(self.index, "first")
        tx.put(self.memory/"FENGWANG.md", "second")
        with self.assertRaises(OSError):
            tx.commit()
        self.assertEqual(before, tree_digest(self.memory))
        self.assertFalse((tx.tmp/"pending").exists())


class Delivery(Project):
    init = ()

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "user.name", "test")
        self.runfc("init", "--agents", "claude", "--hook-mode", "strict")
        self.commit("base")
        self.file = self.p/"中文 文件.md"

    def git(self, *args):
        run_git(self.p, *args)

    def commit(self, label):
        self.git("add", "-A")
        self.git("commit", "-qm", label)

    def gate(self, session="demo", event="stop-gate", **kw):
        return self.runfc("hook", event, stdin_text=json.dumps(dict(session_id=session, **kw))).stdout.strip()

    def start(self, session="demo"):
        return self.gate(session, "session-start")

    def state(self, *flags):
        return self.doc("check", "--strict", *flags, check=False)["delivery"]

    def test_five_same_day_edits_rearm_and_dedupe(self):
        self.start()
        for i in range(5):
            self.file.write_text(str(i))
            self.assertEqual([self.file.name], self.state()["missing"])
            self.assertEqual("block", json.loads(self.gate())["decision"])
            self.assertFalse(self.gate())
            self.assertFalse(self.gate(stop_hook_active=True))
            self.lite("--changed-file", self.file.name)
            self.assertEqual("covered", self.state()["state"])
            self.assertFalse(self.gate())
        self.assertEqual(5, len(list(self.changes.glob("20*.md"))))

    def test_preexisting_unrelated_change_parallel_sessions_and_partial_overlap(self):
        pre = self.p/"before.txt"
        pre.write_text("leave me")
        self.start("a")
        self.assertFalse(self.gate("a"))
        self.file.write_text("first")
        self.start("b")
        self.assertFalse(self.gate("b"))
        self.assertIn(self.file.name, self.gate("a"))
        self.lite("--changed-file", self.file.name)
        self.file.write_text("second")
        self.assertIn(self.file.name, self.gate("b"))
        more = self.p/"other.md"
        more.write_text("ok")
        self.lite("--changed-file", more.name)
        self.assertEqual({pre.name, self.file.name}, set(self.state()["missing"]))
        self.assertNotIn("before.txt", self.gate("a"))
        self.lite("--changed-file", self.file.name)
        self.assertFalse(self.gate("a"))
        self.assertFalse(self.gate("b"))

    def test_worktree_staged_and_commit_ranges(self):
        self.start()
        self.file.write_text("release")
        self.git("add", self.file.name)
        self.assertEqual("uncovered", self.state("--staged")["state"])
        self.lite("--changed-file", self.file.name)
        self.assertEqual("uncovered", self.state("--staged")["state"])
        self.git("add", "fengchao")
        self.assertEqual("covered", self.state("--staged")["state"])
        self.file.write_text("later")
        self.assertEqual("uncovered", self.state()["state"])
        self.assertEqual("covered", self.state("--staged")["state"])
        self.git("commit", "-qm", "release")
        self.assertEqual("covered", self.state("--base", "HEAD~1")["state"])
        self.commit("new change")
        self.assertEqual([self.file.name], self.state("--base", "HEAD~2")["missing"])
        self.assertEqual([self.file.name], self.state("--base", "HEAD~1")["missing"])
        self.assertEqual("unknown", self.state("--base", "nonexistent")["state"])
        self.assertIn(self.file.name, self.gate())

    def test_staged_content_cannot_borrow_worktree_receipt(self):
        self.file.write_text("stage")
        self.git("add", self.file.name)
        self.file.write_text("worktree")
        self.lite("--changed-file", self.file.name)
        self.git("add", "fengchao")
        self.assertEqual("covered", self.state()["state"])
        self.assertEqual("uncovered", self.state("--staged")["state"])
        self.assertEqual(0, self.runfc("check", "--warn", "--staged").returncode)

    def test_staged_rename_deletion_and_branch_switch(self):
        self.file.write_text("source")
        self.commit("before")
        self.start()
        self.git("mv", self.file.name, "next.md")
        self.assertEqual({self.file.name, "next.md"}, set(self.state("--staged")["missing"]))
        self.lite("--changed-file", self.file.name, "--changed-file", "next.md")
        self.git("add", "fengchao")
        self.assertEqual("covered", self.state("--staged")["state"])
        self.commit("rename")
        (self.p/"next.md").unlink()
        self.assertIn("next.md", self.gate())
        self.git("checkout", "-qb", "switch")
        self.assertFalse(self.gate())

    def test_failed_delivery_and_proposal_do_not_count(self):
        self.start()
        self.file.write_text("x")
        self.rule("不存在", "无法修改", "--changed-file", self.file.name, kind="modified", check=False)
        self.runfc("plan", "--title", "草案", "--goal", "g", "--plan", "p")
        self.assertIn(self.file.name, self.gate())
        self.commit("plan only")
        self.assertEqual("uncovered", self.state("--base", "HEAD~1")["state"])


class Boundaries(Project):
    def test_exact_plan_title_beats_partial_active_match_even_after_archive(self):
        self.rule("Ticket review", "Check the transfer record first")
        self.runfc("plan", "--title", "Ticket release bot", "--goal", "reduce waiting", "--plan", "trial")
        self.runfc("archive", "--before", "2099-01-01")
        for _ in range(2):
            hits = self.ask("What about the Ticket release bot?")
            self.assertEqual(["proposed"], [row["state"] for row in hits])
            self.assertIn("archive/", hits[0]["target"])
            self.assertEqual("current", self.ask("Ticket review process")[0]["state"])
            (self.memory/"plan-records/PLAN-INDEX.md").unlink(missing_ok=True)

    def test_link_multiple_tasks_and_logs_once_in_english_and_after_archive(self):
        self.runfc("init", "--memory-only", "--language", "en")
        self.runfc("plan", "--title", "Ticket backlog", "--goal", "review", "--plan", "two steps")
        self.rule("Ticket review", "check the transfer first")
        self.rule("Ticket release", "notify the recipient")
        self.runfc("archive", "--before", "2099-01-01")
        plan = next((self.memory/"plan-records/archive").glob("20*.md"))
        records = sorted((self.tasks/"archive").glob("20*.md"))
        args = ["plan-status", str(plan.relative_to(self.p)), "--status", "implemented"]
        for record in records:
            args.extend(["--link", str(record.relative_to(self.p))])
        self.runfc(*args)
        first = plan.read_text()
        self.runfc(*args)
        self.assertEqual(first, plan.read_text())
        self.assertEqual(2, first.count("](../../task-records/archive/"))
        self.assertEqual(2, first.count("](../../changelog/archive/"))
        self.assertNotIn("to fill in", first)
        self.assertEqual("implemented", self.ask("Ticket backlog")[0]["state"])
        self.runfc("check")

    def test_pending_items_survive_loss_of_heat_and_reject_reheating_on_reads(self):
        self.runfc("hotspot", "--topic", "复核", "--next", "发稿")
        (self.memory/"hotspots.md").unlink()
        before = tree_digest(self.p)
        self.assertEqual("发稿", self.ask("继续", "--no-heat")[0]["description"])
        self.assertEqual("发稿", self.doc("hotspot")["topics"][0]["next"])
        self.assertEqual(before, tree_digest(self.p))
        self.runfc("hotspot", "--topic", "复核", "--done", "--no-heat")
        self.assertEqual([], self.ask("继续"))
        self.assertFalse((self.memory/"hotspots.md").exists())

    def test_agent_change_uses_check_terms_alongside_rejections(self):
        self.rule("供稿", "图片许可复核", "--impact-check", "替换海报后复核许可",
                  "--impact-check", "排期冻结核实", "--topic", "期刊业务")
        self.runfc("conversation", "--summary", "许可基于原图", "--title", "讨论",
                   "--domain", "desk", "--rejected", "海报不得借用旧签名")
        rows = self.ask("换海报", "--intent", "change")
        self.assertIn("排期冻结核实", rows[0]["checks"])
        self.assertIn("rejected", [r["state"] for r in rows])
        self.assertGreater(rows[0]["heat"], 0)

    def test_entry_adjacent_notes_and_topic_persist_through_edit_and_retirement(self):
        self.rule("复审", "需要签字", "--topic", "签核")
        path = self.ctx/"domains/domain-desk.md"
        note = "人工备注[来源](https://example.org/)\n"
        path.write_text(path.read_text().replace("### 规则：复审\n", "### 规则：复审\n"+note))
        self.rule("复审", "电子确认", kind="modified")
        self.assertIn(note, path.read_text())
        self.assertEqual(["签核"], [t["topic"] for t in self.doc("hotspot")["topics"]])
        self.rule("复审", "停止", kind="removed")
        self.assertIn(note, path.read_text())

    def test_correction_preserves_effective_day_and_scope(self):
        self.fact("合作方式", "电话", "--effective", "2012-02-01", "--scope", "甲类")
        self.fact("合作方式", "邮件", "--correction")
        self.assertEqual("邮件", self.ask("合作方式", "--as-of", "2013-01-01", "--scope", "甲类")[0]["description"])
        self.assertEqual([], self.ask("合作方式", "--as-of", "2013-01-01", "--scope", "乙类"))
        self.rule("费率", "每件", "--scope", "新订单")
        self.rule("费率老单", "按月", "--scope", "老订单")
        self.assertEqual("按月", self.ask("费率", "--scope", "老订单")[0]["description"])

    def test_evidence_lite_saved_and_wrong_kind_source_rejected(self):
        self.lite("--evidence", "平台发布凭证")
        self.assertIn("平台发布凭证", next(self.changes.glob("20*.md")).read_text())
        self.fact("邮箱", "运营收件箱")
        path = next(self.dialog.glob("20*.md"))
        before = tree_digest(self.memory)
        proc = self.lite("--from-plan", str(path.relative_to(self.p)), check=False)
        self.assertIn("invalid_source", proc.stderr)
        self.assertEqual(before, tree_digest(self.memory))

    def test_same_scope_duplicate_or_broken_registry_never_mutates(self):
        self.fact("时间", "每月初")
        facts = self.ctx/"project-facts.md"
        text = facts.read_text()
        a = text.index("### 事实：")
        b = text.index("## 已失效事实")
        facts.write_text(text[:b] + text[a:b] + text[b:])
        before = tree_digest(self.memory)
        self.assertIn("duplicate_current", self.fact("时间", "本月底", check=False).stderr)
        self.assertEqual(before, tree_digest(self.memory))
        self.assertNotIn("current", [r["state"] for r in self.ask("时间")])

    def test_archive_after_first_1000_uses_numeric_sequences(self):
        for suffix in ("999", "1000"):
            (self.changes / f"{fc.today()}_{suffix}_old.md").write_text("# old")
        self.runfc("archive", "--before", "2099-01-01")
        self.lite()
        self.assertEqual(1, len(list(self.changes.glob("*_1001_*.md"))))


class HostSafety(Project):
    init = ()

    def test_unselected_host_and_redirected_scaffold_are_left_alone(self):
        with tempfile.TemporaryDirectory() as external:
            notes = Path(external)/"notes.md"
            notes.write_text("# User notes")
            (self.p/"CLAUDE.md").symlink_to(notes)
            self.runfc("init", "--memory-only")
            self.runfc("disable")
            self.runfc("enable")
            self.runfc("uninstall")
            self.assertEqual("# User notes", notes.read_text())
            self.assertNotEqual(0, self.runfc("init", "--agents", "claude", check=False).returncode)
            missing = self.p/"archive/business-context/domains"
            missing.parent.mkdir(parents=True)
            missing.symlink_to(external)
            self.assertNotEqual(0, self.runfc("init", "--memory-only", "--memory-root", "archive",
                                             check=False).returncode)
            self.assertFalse((self.p/".fengchao").exists())
            self.assertEqual([notes], list(Path(external).iterdir()))

    def test_cancel_purge_and_pending_recovery_keep_tools_in_place(self):
        self.runfc("init", "--agents", "claude")
        before = tree_digest(self.p)
        self.assertEqual(130, self.runfc("uninstall", "--purge-memory", check=False).returncode)
        self.assertEqual(before, tree_digest(self.p))
        pending = self.p/".fengchao/tmp/pending"
        pending.mkdir(parents=True)
        (pending/"owner").write_text("9999999")
        before = tree_digest(self.p)
        self.assertNotEqual(0, self.runfc("uninstall", check=False).returncode)
        self.assertEqual(before, tree_digest(self.p))

    def test_malformed_custom_hooks_survive_lifecycle(self):
        host = self.p/".claude/settings.json"
        host.parent.mkdir()
        original = '{"hooks":{"SessionStart":[{"hooks":"custom"}],"Stop":["user-command"]}}'
        host.write_text(original)
        self.runfc("init", "--agents", "claude")
        for action in ("upgrade", "disable", "enable", "uninstall"):
            self.runfc(action)
            self.assertEqual(original, host.read_text())

    def test_custom_host_adapter_survives_install_disable_upgrade_and_uninstall(self):
        path = self.p/".cursor/commands/fengchao-route.md"
        path.parent.mkdir(parents=True)
        path.write_text("自有命令")
        custom = self.p/"opencode.json"
        custom.write_text('{"instructions":["notes.md"]}')
        self.runfc("init", "--agents", "claude,cursor,opencode")
        own = self.p/".claude/commands/fengchao/status.md"
        own.write_text(own.read_text()+"# 手工段落")
        for action in ("upgrade", "disable", "enable", "uninstall"):
            self.runfc(action)
            self.assertIn("手工段落", own.read_text())
            self.assertEqual("自有命令", path.read_text())
            self.assertEqual('{"instructions":["notes.md"]}', custom.read_text())

    def test_memory_root_cannot_traverse_or_replace_tool(self):
        before = tree_digest(self.p)
        for root in (".", "../outside", ".git", ".fengchao/skill"):
            self.assertNotEqual(0, self.runfc("init", "--memory-only", "--memory-root", root, check=False).returncode)
            self.assertEqual(before, tree_digest(self.p))

    def test_no_initialization_on_read_only_or_accidental_write(self):
        self.assertNotEqual(0, self.runfc("fengwang", "--query", "流程", check=False).returncode)
        self.assertNotEqual(0, self.lite(check=False).returncode)
        self.assertEqual([], list(self.p.iterdir()))

    def test_development_hook_uses_source_with_no_installed_copy(self):
        self.runfc("init", "--memory-only")
        source = self.p/"skills"/"fengchao-business-memory"/"scripts"/"fengchao.py"
        source.parent.mkdir(parents=True)
        shutil.copy2(CLI, source)
        result = subprocess.run([sys.executable, "-B", str(source), "hook", "session-start"], cwd=self.p,
                                input="{}", capture_output=True, text=True, check=True,
                                env={k:v for k,v in os.environ.items() if k!="CLAUDE_PROJECT_DIR"})
        context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(str(source), context)
        self.assertNotIn(".fengchao/skill", context)


if __name__ == "__main__":
    unittest.main()
