"""历史记忆兼容。所有数据只在临时项目内生成，走真实命令。"""
import json
import shutil

try:
    from test_v04 import Project, tree_digest
except ImportError:
    from .test_v04 import Project, tree_digest


DOMAIN = "legacy_domain_mismatch"
PLAN = "missing_optional_plan"


class HistoricalRecords(Project):
    def seed(self, en=False):
        """模拟两条互不依赖的旧任务，一条沿用旧分类，一条只有计划引用。"""
        if en:
            self.runfc("init", "--memory-only", "--language", "en")
        self.rule("收稿范围", "只接收本季作品")
        self.rule("复核安排", "复核后排期")
        self.source, self.other = sorted(self.tasks.glob("20*.md"))
        self.domain = self.ctx / "domains/domain-desk.md"
        marker = "## Rule revision" if en else "## 规则版本"
        for path in (self.source, self.other):
            original, sep, _ = path.read_text().partition(marker)
            self.assertTrue(sep)
            path.write_text(original)
        self.source.write_text(self.source.read_text().replace("**：desk", "**：general", 1))
        heading = "- **From plan**：\n- none" if en else "- **关联 plan**：\n- 无"
        self.link = "- [旧方案](../plan-records/outline.md)"
        self.other.write_text(self.other.read_text().replace(heading, heading.splitlines()[0]+"\n"+self.link))
        self.assertIn(self.link, self.other.read_text())

    def warnings(self, data):
        self.assertEqual("warn", data["status"], data)
        self.assertEqual([DOMAIN, PLAN], sorted(d["code"] for d in data["diagnostics"]))
        for d in data["diagnostics"]:
            self.assertEqual("warning", d["severity"])
            self.assertTrue(d["fix"])
            self.assertRegex(d["target"], r"\.md:\d+$")

    def test_upgrade_lookup_reindex_restore_and_continue(self):
        self.seed()
        original = tree_digest(self.memory)
        self.runfc("upgrade")
        self.assertEqual(original, tree_digest(self.memory))
        before = tree_digest(self.p)
        self.warnings(self.doc("check"))
        text = self.runfc("check").stdout
        for part in ("收稿范围", "desk", "general", self.source.name, self.other.name, "outline.md"):
            self.assertIn(part, text)
        doctor = self.doc("doctor")
        self.assertTrue({DOMAIN, PLAN} <= {d["code"] for d in doctor["diagnostics"]})
        status = self.doc("status")
        self.assertEqual(0, status["structure_errors"])
        self.assertGreaterEqual(status["quality"]["warnings"], 2)
        for intent in ("current", "change"):
            first = self.ask("收稿范围", "--intent", intent, "--domain", "desk")[0]
            self.assertEqual(("current", "desk", "只接收本季作品"),
                             (first["state"], first["domain"], first["description"]))
            self.assertEqual(self.source, self.memory/first["source"])
        self.assertEqual(before, tree_digest(self.p))
        # 移除一个派生索引，检查预览、应用、幂等和备份回退。
        self.index.unlink()
        before = tree_digest(self.p)
        tasks = tree_digest(self.tasks)
        preview = self.doc("compact", "--reindex")
        self.warnings(preview)
        self.assertTrue(preview["changes"])
        self.assertEqual(before, tree_digest(self.p))
        applied = self.doc("compact", "--reindex", "--apply")
        self.warnings(applied)
        self.assertEqual(preview["changes"], applied["changes"])
        self.assertEqual([], self.doc("compact", "--reindex")["changes"])
        self.assertEqual(tasks, tree_digest(self.tasks))
        self.runfc("compact", "--restore", applied["backup"], "--apply")
        self.assertFalse(self.index.exists())
        self.runfc("compact", "--reindex", "--apply")
        saved = {p: p.read_bytes() for p in (self.source, self.other)}
        self.warnings(json.loads(self.rule("封面", "保留署名", "--format", "json").stdout))
        self.warnings(json.loads(self.fact("入口", "编辑台", "--format", "json").stdout))
        self.rule("收稿范围", "全年收稿", kind="modified")
        self.assertEqual("全年收稿", self.ask("收稿范围")[0]["description"])
        self.assertEqual(saved, {p: p.read_bytes() for p in saved})
        self.assertEqual([PLAN], [d["code"] for d in self.doc("check")["diagnostics"]])
        self.assertFalse((self.memory/"plan-records/outline.md").exists())

    def test_english_records_and_archive(self):
        self.seed(en=True)
        self.warnings(self.doc("check"))
        self.runfc("archive", "--before", "2099-01-01")
        self.warnings(self.doc("check"))
        self.assertEqual("current", self.ask("收稿范围")[0]["state"])
        self.warnings(self.doc("compact", "--reindex"))

    def assert_blocked(self, code):
        before = tree_digest(self.p)
        for cmd in (("check",), ("compact", "--reindex"), ("compact", "--reindex", "--apply")):
            result = self.runfc(*cmd, "--format", "json", check=False)
            self.assertEqual(1, result.returncode, (cmd, result.stdout, result.stderr))
            errors = [d for d in json.loads(result.stdout)["diagnostics"] if d["severity"] == "error"]
            self.assertIn(code, [d["code"] for d in errors])
        self.assertNotEqual(0, self.rule("新规", "复核后采用", check=False).returncode)
        self.assertEqual(before, tree_digest(self.p))

    def test_legacy_mismatch_requires_exact_and_unambiguous_proof(self):
        self.seed()
        original = self.source.read_text()
        for damaged in (original.replace("只接收本季作品", "只接收去年作品"),
                        original.replace("收稿范围（change-kind", "其他范围（change-kind"),
                        original.replace("## 最终确认的业务规则", "## 讨论稿"),
                        original + "\n## 最终确认的业务规则\n\n另一份口径\n"):
            with self.subTest(size=len(damaged)):
                self.source.write_text(damaged)
                self.assert_blocked("invalid_source")
                self.assertEqual("uncertain", self.ask("收稿范围")[0]["state"])
        self.source.write_text(original)
        original_rule = self.domain.read_text()
        self.domain.write_text(original_rule.replace(
            self.source.name+")", self.source.name+") [另一个](../../task-records/"+self.other.name+")"))
        self.assert_blocked("invalid_source")
        self.domain.write_text(original_rule)
        twin = self.domain.with_name("domain-another.md")
        shutil.copyfile(self.domain, twin)
        self.assert_blocked("invalid_source")
        self.assertEqual("uncertain", self.ask("收稿范围", "--domain", "desk")[0]["state"])
        twin.unlink()
        self.source.unlink()
        self.assert_blocked("invalid_source")

    def test_versioned_source_remains_strict(self):
        self.rule("排版", "两栏")
        record = next(self.tasks.glob("20*.md"))
        record.write_text(record.read_text().replace("**：desk", "**：other"))
        self.assert_blocked("invalid_source")
        self.assertEqual("uncertain", self.ask("排版")[0]["state"])
        self.assertNotIn(DOMAIN, self.runfc("check", check=False).stdout)
        before = tree_digest(self.p)
        for action in ("modified", "removed"):
            result = self.rule("排版", "新内容", kind=action, check=False)
            self.assertIn("invalid_source", result.stderr)
        self.assertEqual(before, tree_digest(self.p))

    def test_early_unstructured_task_cannot_prove_domain_transfer(self):
        self.rule("归档", "按月整理")
        task = next(self.tasks.glob("20*.md"))
        manual = "# 早期手写交付\n\n- **领域**：desk\n\n已落实按月归档。\n"
        task.write_text(manual)
        self.runfc("check")
        task.write_text(manual.replace("desk", "other"))
        self.assert_blocked("invalid_source")
        self.assertEqual("uncertain", self.ask("归档")[0]["state"])

    def test_compatibility_cannot_mask_a_conflict_or_missing_fact(self):
        self.seed()
        self.fact("结算方式", "转账")
        record = next(self.dialog.glob("20*.md"))
        record.write_text(record.read_text().replace("**：转账", "**：现金"))
        self.assert_blocked("invalid_source")
        before = tree_digest(self.p)
        self.assertIn("invalid_source", self.fact("结算方式", "汇款", check=False).stderr)
        self.assertEqual(before, tree_digest(self.p))
        record.write_text(record.read_text().replace("**：现金", "**：转账"))
        self.domain.write_text(self.domain.read_text().replace("规则：复核安排", "规则：收稿范围"))
        self.assert_blocked("duplicate_current")

    def test_multiple_optional_links_and_resolved_history(self):
        self.seed()
        second = "- [初稿](../plan-records/archive/first.md#section)"
        self.other.write_text(self.other.read_text().replace(self.link, self.link+"\n"+second))
        result = self.doc("check")
        self.assertEqual(2, sum(d["code"] == PLAN for d in result["diagnostics"]))
        archive = self.memory/"plan-records/archive"
        archive.mkdir(exist_ok=True)
        (archive/"first.md").write_text("# 初稿")
        (archive.parent/"outline.md").write_text("# 完稿")
        self.source.write_text(self.source.read_text().replace("**：general", "**：desk", 1))
        self.assertEqual("ok", self.doc("check")["status"])

    def test_only_stored_optional_plan_links_warn(self):
        self.seed()
        original = self.other.read_text()
        for candidate in (
                original + "\n"+self.link+"\n",
                original.replace("plan-records/outline.md", "plan-records/../task-records/outline.md"),
                original.replace("关联 plan", "关联 conversation"),
                original.replace("outline.md", "attachments.pdf")):
            self.other.write_text(candidate)
            self.assert_blocked("broken_link")
        self.other.write_text(original)
        before = tree_digest(self.p)
        result = self.rule("新规", "立即执行", "--from-plan", "outline.md", check=False)
        self.assertEqual(1, result.returncode)
        self.assertIn("invalid_source", result.stderr)
        result = self.rule("新规", "立即执行", "--evidence", "[未存档](../plan-records/outline.md)",
                           check=False)
        self.assertIn("broken_link", result.stderr)
        self.assertNotIn("created ", result.stdout)
        self.assertEqual(before, tree_digest(self.p))
        self.index.write_text(self.index.read_text()+"\n- [遗漏](plan-records/outline.md)\n")
        self.assert_blocked("broken_link")
