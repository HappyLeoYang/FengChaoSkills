"""离线检索评测。可指定旧 CLI 同题对照。每组最后两题只用于验收。"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills/fengchao-business-memory/scripts/fengchao.py"
# 每个案例保存主题、第一版理由、当前内容、必须检查的下游、已否决做法。
DATA = [
    ("设计单审核", "漏批风险，主管经理两级审核", "主管经理总监三级审批", "复核出图权限和旧图引用", "不要按 userId 判断管理员"),
    ("销售换图", "旧图覆盖导致追溯困难", "退回销售后新建版本", "检查冻结状态和审批重启", "禁止覆盖已签核的图纸"),
    ("首发档期", "周五排期与赛事冲突", "每周一上午首发", "同步平台定时发布队列", "不接受未经校对直接发布"),
    ("客户退款", "人工核算遗漏运费", "运费单独核算", "核对原路退还和对账单", "拒绝用余额替代退款"),
    ("运费豁免", "老订单有旧合同条款", "签约客户可申请减免", "回查签订日期与特约条款", "不可按今天价格重算旧单"),
    ("公章借用", "纸质表格经常遗失", "双人审批并登记", "检查保管人和归还时限", "不得由申请人自审"),
    ("会员权益", "跨区续费争议", "按签约区域发放", "核实历史续期优惠", "不允许共享兑换码"),
    ("校稿交接", "漏掉封面署名", "发布前双人检查署名", "核查封面和原稿作者", "不使用默认作者名"),
    ("Invoice review", "missing cost center", "finance signs twice", "verify ledger lock", "never bypass compliance"),
    ("仓储盘点", "多仓重复统计", "各仓按批次盘点", "核对出库锁和在途量", "不能删除差异行"),
]
PROMPTS = {
    "current": ["现在设计单要几级审核", "销售换图怎么处理", "首发档期在哪天", "客户退款怎么算",
                "运费豁免", "借用公章要求", "会员权益怎么发", "校稿交接现在什么规定",
                "Invoice review process", "仓储盘点的规定"],
    "state": ["legacyReview", "obsoleteImage", "旧排期页", "退款旧后台", "过期价目表",
              "印章小程序", "废案迁移白金卡", "拟议自动发文", "Proposed invoice bot", "废弃备货计划"],
    "unknown": ["陨石标本", "纺织图鉴", "量子纠缠", "星海航行", "飞船燃料", "春季花粉",
                "emptyUnrelatedKey", "重名流程", "unmapped identifier", "重复确认方式"],
}
GROUPS = ("current", "state", "history", "rejected", "change", "unknown")


def cli(project, executable, *args):
    return subprocess.run([sys.executable, "-B", str(executable), *args], cwd=project,
                          capture_output=True, text=True, check=True,
                          env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}).stdout


def seed(project, exe, modern):
    def run(*args):
        return cli(project, exe, *args)

    run("init", "--memory-only", "--project-name", "Fixture")
    for i, (name, reason, value, impact, rejected) in enumerate(DATA):
        domain = "work" + str(i)
        for kind, content in [("added", reason), ("modified", value)]:
            args = ["maintain", "--title", name + ("初版" if kind == "added" else "调整"),
                    "--summary", content, "--implementation", "手册已更新", "--domain", domain,
                    "--rule-name", name, "--change-kind", kind, "--business-change", content,
                    "--scenario", name + "办理", "--validation", "样例核对", "--evidence", "手册"]
            if kind == "modified":
                args.extend(["--risk", impact])
                if modern:
                    args.extend(["--impact-check", impact])
            run(*args)
        run("conversation", "--domain", domain, "--title", name + "取舍",
            "--summary", "背景" * 65 if i % 2 else "适用范围已经确认", "--rejected", rejected)
        old = PROMPTS["state"][i]
        if i < 6:
            run("conversation", "--domain", domain, "--title", "登记", "--summary", "确认入口",
                "--confirmed-fact", name + "渠道=" + old)
            update = ["--retire-fact", name+"渠道"] if i % 2 else ["--confirmed-fact", name+"渠道=新平台"]
            run("conversation", "--domain", domain, "--title", "变更", "--summary", "确认入口变化", *update)
        else:
            run("plan", "--domain", domain, "--title", old, "--goal", "试验", "--plan", "未落地",
                "--status", "abandoned" if i in (6, 9) else "proposed")
    for key in PROMPTS["unknown"][7::2]:
        for domain in ("north", "south"):
            run("maintain", "--title", key, "--summary", domain, "--implementation", domain,
                "--business-change", domain, "--rule-name", key, "--domain", domain)


def freeze_dates(project):
    # 只处理已生成的一次性样本，保证跨天重跑时记录日期和同日先后次序一致。
    root = project / "fengchao"
    dates = sorted({r.name[:10] for r in root.rglob("20*_*.md")})
    if len(dates) != 1:
        raise RuntimeError("样本跨日，请重新生成")
    for path in list(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8").replace(dates[0], "2024-06-10")
        path.write_text(re.sub(r"2024-06-10 \d\d:\d\d", "2024-06-10 12:00", text), encoding="utf-8")
        if path.name.startswith(dates[0]):
            path.rename(path.with_name(path.name.replace(dates[0], "2024-06-10", 1)))


def question(group, i):
    name, reason, value, impact, rejected = DATA[i]
    if group in PROMPTS:
        return PROMPTS[group][i]
    if group == "rejected":
        return rejected.split(" ", 1)[-1] if i in (0, 8) else rejected[2:]
    return name + (" 的来历" if group == "history" else " 准备修改")


def grade(root, group, i, payload):
    name, reason, value, impact, rejected = DATA[i]
    results = payload.get("results", [])[:3]
    first = results[:1] if group == "current" else results
    wrong = False
    expected = {"current": value, "history": reason, "change": impact, "rejected": rejected}.get(group)
    passed = False
    detail = []
    for row in first:
        path = root / row["target"]
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        state = row.get("state", row.get("type"))
        if state == "current" and group in ("state", "unknown"):
            wrong = True
        snippet = row.get("description", "")
        detail.append(state + "/" + path.name.split("_")[-1])
        if group == "current":
            passed = name in content and value in content and "domains/" in row["target"] and (
                row.get("name", name) == name and state == "current" and row.get("source")
                and (root / row["source"]).is_file())
        elif group == "history":
            passed |= "task-records/" in row["target"] and reason in content and name in content
        elif group == "rejected":
            passed |= "conversation-records/" in row["target"] and rejected in content and name in content
        elif group == "change":
            passed |= (expected in content and name in content and
                       (expected in " ".join(row.get("checks", [])) or expected in snippet))
        elif group == "state":
            passed |= (state in (("retired", "superseded") if i < 6 else ("abandoned", "proposed"))
                       and PROMPTS[group][i] in content)
    if group == "unknown":
        passed = (not results if i not in (7, 9) else
                  any(d["code"] == "ambiguous_match" for d in payload.get("diagnostics", [])))
    # 旧 CLI 以文件命中计分。候选版还必须提供准确状态、原文和可用来源。
    if "intent" in payload:
        passed = bool(passed)
        if group == "current":
            passed &= bool(first and first[0]["description"] == value and first[0]["domain"] == "work"+str(i))
        if group == "history":
            passed &= any(r["state"] == "current" and r["description"] == value for r in results)
        if group == "change":
            passed &= any(r["state"] == "current" and r["name"] == name and impact in r["checks"]
                          and (root/r["source"]).is_file() for r in results)
        if group == "rejected":
            passed &= any(r["state"] == "rejected" and r["description"] == rejected and
                          r["domain"] == "work"+str(i) for r in results)
        if group == "state":
            expected_state = (("retired" if i % 2 else "superseded") if i < 6 else
                              ("abandoned" if i in (6, 9) else "proposed"))
            passed &= any(r["state"] == expected_state and PROMPTS[group][i] in
                          (root/r["target"]).read_text(encoding="utf-8") for r in results)
        for row in payload["results"]:
            if row["state"] == "current":
                wrong |= bool(row["type"] not in ("context", "fact") or
                              not (root/row["source"]).is_file() or
                              row["description"] not in (root/row["target"]).read_text(encoding="utf-8"))
    return bool(passed and not wrong), wrong, ", ".join(detail) or "—"


def evaluate(exe, final=False):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        modern = "--intent" in cli(project, exe, "fengwang", "--help")
        seed(project, exe, modern)
        freeze_dates(project)
        for group in GROUPS:
            for i in range(10 if final else 8):
                q = question(group, i)
                mode = group if group in ("history", "change") else "current"
                args = ["--intent", mode] if modern else []
                result = json.loads(cli(project, exe, "fengwang", "--query", q, "--format", "json", *args))
                ok, unsafe, hits = grade(project/"fengchao", group, i, result)
                yield (group, i, q, ok, unsafe, hits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, default=CLI)
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--report", type=Path)
    flags = parser.parse_args()
    rows = list(evaluate(flags.cli.resolve(), flags.final))
    if flags.report:
        flags.report.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = False
    for group in GROUPS:
        cases = [r for r in rows if r[0] == group]
        misses = [r[2] for r in cases if not r[3]]
        print(group, len(cases)-len(misses), "/", len(cases), "missed", misses)
        failed |= len(misses) > int(group in ("history", "rejected", "change"))
    raise SystemExit(int(failed or any(r[4] or (r[0] == "change" and r[1] == 1 and not r[3]) for r in rows)))
