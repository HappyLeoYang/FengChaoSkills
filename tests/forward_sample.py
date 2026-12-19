"""在两个全新目录复现跨会话接手材料。使用本地 v0.3.0 与候选版，不调用模型。"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from distribution import SOURCE


def prepare(folder, cli, modern):
    folder.mkdir()
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

    def run(*args):
        subprocess.run(args, check=True, cwd=folder, capture_output=True, env=env)

    def fc(*args):
        run(sys.executable, "-B", str(cli), *args)

    run("git", "init", "-q")
    fc("init", "--project-name", "纸航周刊", "--agents", "agents")
    (folder / "发稿台").mkdir()
    page = folder / "发稿台/首屏.txt"
    page.write_text("稿件列表", encoding="utf-8")
    checks = ["替换封面后重新发起版权签核，核实是否锁定排期", "复核两端定时队列与缩略图缓存"]
    for kind, rule in [("added", "责编和主编两人依次确认"), ("modified", "责编、主编、版权专员依次签核后排期")]:
        initial = kind == "added"
        reason = ("早期只接自有图库，责编与主编双人确认即可。" if initial else
                  "出现外购图授权范围争议，因此增加版权专员复核。未记录批准人。")
        extra = []
        if modern and not initial:
            for check in checks:
                extra.extend(["--impact-check", check])
        fc("maintain", "--domain", "press", "--rule-name", "外稿发布",
           "--title", "外稿发布双人确认" if initial else "外稿发布加签",
           "--business-change", rule, "--change-kind", kind, "--summary", reason,
           "--scenario", "项目收到约稿，责编提交待排文章",
           "--implementation", "发稿台按顺序发送签核通知",
           "--evidence", "定稿单与流程验收表", "--validation", "排期前完成签核",
           "--risk", "历史流程" if initial else "；".join(checks)+"。", *extra)
    fc("conversation", "--domain", "press", "--title", "外稿发布例会",
       "--summary", "换封面时有些人提议节约检查时间。授权对象是每张具体的图片，前一张图片的记录不能转给新图。",
       "--rejected", "外稿禁止沿用旧封面的版权签核结果，换图必须重审。")
    fc("plan", "--domain", "press", "--title", "外稿发布绿色通道", "--goal", "节约时间", "--plan", "免审首发")
    run("git", "add", "-A")
    run("git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.org", "-c", "commit.gpgsign=false",
        "commit", "-qm", "初始资料")
    page.write_text("本周待排", encoding="utf-8")
    fc("maintain", "--title", "修正首屏标题", "--summary", "匹配栏目名",
       "--implementation", "首屏标题改为本周待排",
       "--changed-file", "发稿台/首屏.txt", "--validation", "已对照定稿页")
    page.write_text("本周待排 · 截稿前", encoding="utf-8")
    print(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old_skill", type=Path, help="v0.3.0 独立目录")
    parser.add_argument("out", type=Path, help="新建的测试目录，必须不存在")
    flags = parser.parse_args()
    previous = flags.old_skill.resolve() / "scripts/fengchao.py"
    if not previous.is_file() or "0.3.0" not in subprocess.check_output(
            [sys.executable, "-B", str(previous), "--version"], text=True):
        parser.error("请传入 v0.3.0 的完整技能目录")
    flags.out.mkdir()
    prepare(flags.out / "garden", previous, False)
    prepare(flags.out / "lake", SOURCE / "scripts/fengchao.py", True)
