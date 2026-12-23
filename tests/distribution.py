"""只复制技能白名单，和同源 wheel 的安装、入口、使用及卸载进行对照。"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/"skills/fengchao-business-memory"
ALLOWED = re.compile(r"^(?:__init__\.py|LICENSE|SKILL\.md|agents/openai\.yaml|references/[a-z-]+\.md|scripts/[a-z_]+\.py)$")


def files(root):
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in sorted(root.rglob("*"))
            if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store"}


def check_source():
    inventory = files(SOURCE)
    assert inventory["LICENSE"] == (ROOT/"LICENSE").read_bytes()
    assert inventory["SKILL.md"].startswith(b"---\nname: fengchao-business-memory\n")
    assert "agents/openai.yaml" in inventory and "scripts/fengchao.py" in inventory
    for rel, data in inventory.items():
        assert ALLOWED.fullmatch(rel), rel
        assert not (SOURCE/rel).is_symlink()
        # 分发资产中的路径示例只使用占位目录，避免把真实服务地址带入安装包。
        assert not re.search(rb"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", data), rel
        assert not re.search(rb"\b(?:GET|POST|PUT|PATCH|DELETE) /(?!example/)[\w.-]+/", data), rel
        for forbidden in (b"/Users/", b"/home/", b"/private/tmp/", b"/var/folders/"):
            assert forbidden not in data, (rel, forbidden)
        if rel.endswith(".md"):
            for ref in re.findall(r"\]\(([^)]*)\)", data.decode()):
                if "://" not in ref and not ref.startswith(("#", "domains/", "../", "task-records/",
                                                            "conversation-records/", "project-facts.md")):
                    assert (SOURCE/rel).parent.joinpath(ref.split("#")[0]).is_file(), (rel, ref)
    return inventory


def check_sdist(sdist, inventory):
    """只读检查源码包，防止构建工具隐式加入测试、缓存或项目记忆。"""
    assets = {}
    allowed = {"LICENSE", "README.md", "MANIFEST.in", "pyproject.toml", "setup.cfg", "PKG-INFO"}
    prefix = "skills/fengchao-business-memory/"
    with tarfile.open(sdist, "r:gz") as archive:
        for member in archive:
            root, _, rel = member.name.partition("/")
            assert root == sdist.name.removesuffix(".tar.gz") and ".." not in Path(rel).parts, member.name
            if member.isdir():
                continue
            assert member.isfile(), member.name
            if rel.startswith(prefix):
                with archive.extractfile(member) as data:
                    assets[rel[len(prefix):]] = data.read()
            else:
                assert rel in allowed or re.fullmatch(r"fengchao_skills\.egg-info/[\w.-]+", rel), rel
    assert assets == inventory, sorted(set(assets)^set(inventory))
    print("Source distribution parity", len(assets))


def install_wheel(wheel, target, inventory):
    with zipfile.ZipFile(wheel) as archive:
        assets = {name.removeprefix("fengchao_skill/"): archive.read(name)
                  for name in archive.namelist() if name.startswith("fengchao_skill/")}
        assert assets == inventory, sorted(set(assets)^set(inventory))
        assert all(name.startswith("fengchao_skill/") or ".dist-info/" in name for name in archive.namelist())
    subprocess.run([sys.executable, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-index",
                    "--no-compile", "--no-deps", "--disable-pip-version-check", "--target", str(target), str(wheel)],
                   cwd=target.parent, check=True, capture_output=True)
    return [sys.executable, "-B", "-I", "-c",
            "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_path(sys.argv.pop(1),run_name='__main__')", str(target), str(target/"bin/fengchao-skills")]


def exercise(path, command):
    path.mkdir()
    (path/"AGENTS.md").write_bytes(b"keep this line\r\n\r\n")
    (path/"CLAUDE.md").write_bytes(b"keep without trailing newline")
    (path/".claude").mkdir()
    settings = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo ok"}]}]}, "env": {"MODE": "test"}}
    (path/".claude/settings.json").write_text(json.dumps(settings))
    original = files(path)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "CLAUDE_PROJECT_DIR")}
    statuses = []

    def run(*args, installed=False, subdir=False, status=0, payload=""):
        cli = [sys.executable, "-B", str(path/".fengchao/skill/scripts/fengchao.py")] if installed else command
        r = subprocess.run(cli+list(args), cwd=path/"nested" if subdir else path,
                           capture_output=True, env=env, input=payload.encode())
        assert r.returncode == status, (args, r.stdout, r.stderr)
        statuses.append(r.returncode)
        return r.stdout.decode()

    version = re.search(r'^version = "([^"]+)"', (ROOT/"pyproject.toml").read_text(), re.M).group(1)
    assert run("--version").strip() == "fengchao " + version
    run("fengwang", "--query", "外稿", status=1)
    assert original == files(path)
    run("init", "--agents", "all", "--project-name", "独立验收",
        "--memory-root", "项目 记忆", "--language", "en")
    assert json.loads((path/"opencode.json").read_text())["instructions"] == ["AGENTS.md", "项目 记忆/FENGWANG.md"]
    catalog = json.loads(run("agents", "--format", "json", installed=True))["agents"]
    assert {row["id"] for row in catalog if row["state"] == "configured"} == {
        "codex", "claude-code", "opencode", "cursor", "agents", "antigravity",
        "deepseek-harness", "kimi-code", "zcode", "qoder", "pi",
    }
    assert {row["id"] for row in catalog if row["state"] == "manual_import"} == {"claude-app", "kimi"}
    for client, folder in (("claude", "claude-app"), ("kimi", "kimi")):
        package = path.parent / f"{path.name}-{client}.zip"
        run("export-client", client, "--out", str(package))
        with zipfile.ZipFile(package) as archive:
            assert archive.namelist() == ["fengchao-business-memory/SKILL.md"]
            assert archive.read(archive.namelist()[0]) == (ROOT/"adapters"/folder/"SKILL.md").read_bytes()
    installed = files(path/".fengchao/skill")
    hosts = {k:v for k,v in files(path).items() if not k.startswith((".fengchao/", "项目 记忆/"))}
    (path/"nested").mkdir()
    run("plan", "--title", "Plan", "--goal", "goal", "--plan", "draft", installed=True)
    run("conversation", "--title", "Fact", "--summary", "confirmed", "--confirmed-fact", "Desk=Press",
        "--domain", "press", installed=True)
    run("maintain", "--title", "Delivery", "--summary", "handoff", "--implementation", "manual",
        "--business-change", "Check signatures", "--rule-name", "Article", "--domain", "press",
        "--scenario", "before release", "--impact-check", "confirm queue", "--evidence", "manual",
        "--validation", "reviewed", installed=True)
    route = json.loads(run("fengwang", "--query", "Article", "--intent", "change", "--format", "json",
                           installed=True, subdir=True))
    first = route["results"][0]
    assert first["description"] == "Check signatures" and first["state"] == "current"
    assert "confirm queue" in first["checks"] and (path/"项目 记忆"/first["source"]).is_file()
    assert "Press" in run("fengwang", "--query", "Desk", installed=True)
    started = json.loads(run("progress", "start", "--id", "edition-8", "--title", "Cover",
                             "--goal", "Verify web rights", "--summary", "Draft ready",
                             "--confirmed-next", "Review licence", "--constraint", "Do not publish",
                             "--format", "json"))["progress"]
    resumed = json.loads(run("fengwang", "--query", "continue", "--format", "json",
                             installed=True, subdir=True))["results"][0]
    assert resumed["event_id"] == started["event_id"] and resumed["constraint"] == "Do not publish"
    assert resumed["confirmed_next"] == "Review licence"
    run("progress", "done", "--id", "edition-8", "--summary", "Review complete", "--clear-confirmed",
        "--expect", resumed["event_id"], "--validation", "Checked signed receipt", installed=True)
    past = json.loads(run("progress", "--format", "json"))["results"][0]
    assert past["state"] == "done" and past["historical"] and "confirmed_next" not in past
    msg = run("hook", "session-start", installed=True, subdir=True, payload="{}")
    assert str(path.resolve()/".fengchao/skill/scripts/fengchao.py") in json.loads(msg)["hookSpecificOutput"]["additionalContext"]
    memory = files(path/"项目 记忆")
    run("upgrade", installed=True)
    run("check", installed=True)
    run("disable", installed=True)
    for key, value in original.items():
        if key.endswith(".json"):
            assert json.loads((path/key).read_bytes()) == settings
        else:
            assert (path/key).read_bytes() == value
    run("enable", installed=True)
    assert all((path/k).read_bytes() == v for k, v in hosts.items())
    shutil.rmtree(path/".fengchao/skill")
    run("upgrade")
    assert files(path/".fengchao/skill") == installed
    run("check", installed=True)
    run("uninstall", installed=True)
    assert not (path/".fengchao").exists()
    assert memory == files(path/"项目 记忆")
    assert {k for k in files(path) if not k.startswith("项目 记忆/")} == set(original)
    return installed, hosts, route, statuses


def verify(wheel=None, sdist=None):
    inventory = check_source()
    if sdist:
        check_sdist(sdist, inventory)
    with tempfile.TemporaryDirectory(prefix="蜂巢 单独分发 ") as base:
        root = Path(base).resolve()
        package = root/"fengchao-business-memory"
        for name, data in inventory.items():
            dest = package/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        expected = exercise(root/"from folder", [sys.executable, "-I", "-B", str(package/"scripts/fengchao.py")])
        if wheel:
            cmd = install_wheel(wheel.resolve(), root/"wheel", inventory)
            actual = exercise(root/"from wheel", cmd)
            for label, a, b in zip(("skill", "host files", "query", "exit codes"), actual, expected):
                assert a == b, label
        print("Skill inventory", len(inventory), "installed", len(expected[0]), "host entries", len(expected[1]),
              "commands", len(expected[3]), "wheel parity", bool(wheel))
        print("CLI sha256", hashlib.sha256(inventory["scripts/fengchao.py"]).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--sdist", type=Path)
    flags = parser.parse_args()
    verify(flags.wheel, flags.sdist)
