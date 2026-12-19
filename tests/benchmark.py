"""离线基准，真实 CLI 冷启动，统计打开的记忆文档及其累计文件大小。"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CLI = Path(__file__).resolve().parents[1]/"skills/fengchao-business-memory/scripts/fengchao.py"
TRACE = r"""
import json, os, sys, runpy
root = os.path.realpath("fengchao") + os.sep
seen = []
def audit(evt, args):
    if evt == "open" and isinstance(args[0], str) and args[0].endswith(".md") and args[1] == "r":
        name = os.path.realpath(args[0])
        if name.startswith(root) and os.path.isfile(name):
            seen.append((name[len(root):], os.path.getsize(name)))
sys.addaudithook(audit)
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    print(json.dumps(seen), file=sys.stderr)
"""


def execute(p, cli, *args, trace=False, stdin=""):
    command = [sys.executable, "-B"] + (["-c", TRACE] if trace else []) + [str(cli), *args]
    t0 = time.perf_counter()
    result = subprocess.run(command, cwd=p, capture_output=True, input=stdin.encode(),
                            check=True, env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
    return (time.perf_counter()-t0)*1000, result.stdout, result.stderr


def times(p, cli, n, *args, **kw):
    runs = [execute(p, cli, *args, **kw)[0] for _ in range(n)]
    return dict(p50_ms=round(statistics.median(runs), 2), max_ms=round(max(runs), 2))


def measure(cli, repeats):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        execute(p, cli, "init", "--agents", "claude", "--project-name", "bench")
        execute(p, cli, "maintain", "--title", "稿件复核", "--summary", "避免漏签",
                "--implementation", "平台已调整", "--domain", "press", "--rule-name", "稿件复核",
                "--business-change", "双人签字", "--scenario", "发稿前", "--evidence", "回执",
                "--validation", "核对签名")
        execute(p, cli, "maintain", "--title", "旧版撤回", "--summary", "撤回旧图",
                "--implementation", "已下架")
        index = p/"fengchao/memory-map.md"
        original = index.read_text()
        for amount in (100, 1000, 10000, 30000):
            # 只对索引行扩容。无关行永不命中，命中的条目与来源均为 CLI 创建的真实文件。
            with index.open("w") as f:
                f.write(original)
                for i in range(amount):
                    rel = ("archive/" if i % 10 else "")+f"2015-01-01_{i:03d}_样本.md"
                    f.write(f"| task | historical | supply | 采购 库管 {i} | [样本{i}](task-records/{rel}) | 原料采购 |\n")
            for query in ("稿件复核", "旧版撤回"):
                args = ("fengwang", "--query", query, "--format", "json")
                _, data, trace = execute(p, cli, *args, trace=True)
                reads = json.loads(trace)
                top = json.loads(data)["results"][0]
                assert (p/"fengchao"/top["target"]).is_file() and len(data) <= 4096
                yield dict(query=query, rows=amount, map_bytes=index.stat().st_size, out_bytes=len(data),
                           files=len(reads), read_bytes=sum(v for _, v in reads), target=top["target"],
                           map_read=any(name == "memory-map.md" for name, _ in reads),
                           **times(p, cli, repeats, *args))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=p, check=True)
        execute(p, cli, "init", "--agents", "claude", "--project-name", "sample")
        for event in ("session-start", "stop-gate"):
            samples = []
            for i in range(repeats):
                payload = json.dumps({"session_id": f"bench{i}"})
                if event == "stop-gate":
                    (p/"one.txt").write_text(str(i))
                ms, data, _ = execute(p, cli, "hook", event, stdin=payload)
                assert b"maintain" in data
                samples.append(ms)
            yield dict(event=event, p50_ms=round(statistics.median(samples), 2), max_ms=round(max(samples), 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, default=CLI)
    parser.add_argument("--repeats", type=int, default=5)
    opts = parser.parse_args()
    print(json.dumps(list(measure(opts.cli.resolve(), opts.repeats)), indent=2, ensure_ascii=False))
