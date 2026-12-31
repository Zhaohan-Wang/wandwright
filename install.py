#!/usr/bin/env python3
"""Local installer for an extracted Wandwright repository. No network access."""

import argparse
import os
import shutil
import stat
import sys
from importlib import metadata
from pathlib import Path

NAME = "wandwright"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FOLDERS = ("agents", "assets", "references", "scripts")
REQUIRED = {
    "scripts/form.py", "scripts/carving.py", "scripts/compose.py", "scripts/distinct.py",
    "scripts/finial.py", "scripts/loft.py", "scripts/silhouettes.py", "scripts/profiles.py",
    "references/baseline.json", "references/LICENSE", "references/NOTICE.md",
    "SKILL.md", "agents/openai.yaml", "assets/page.html", "assets/viewer.js",
    "assets/printers.html", "assets/contours.css", "assets/contours.js", "assets/quote-frame.svg",
    *(f"assets/tab{i}.svg" for i in range(4)),
    "scripts/still.py", "scripts/render_match.py", "scripts/motion_lod.py",
    "scripts/studio_render.py", "scripts/inspect_mesh.py", "scripts/presets.py",
    "assets/printing.js", "assets/posters.js", "assets/deck.js", "assets/layout.css", "assets/shop.png",
    "assets/case.svg", "assets/zh-sans.woff2", "assets/zh-serif.woff2",
    "assets/OFL-sans.txt", "assets/OFL-serif.txt", "references/run.md",
    "references/attributes.json", "scripts/forge.py", "scripts/print_options.py",
    "scripts/gallery.py", "scripts/joinery.py", "scripts/fit_sample.py",
    "scripts/rationale.py", "scripts/audit.py", "scripts/wandlore.py", "scripts/palette.py",
    "references/reasons.json", "references/rationale.md", "references/example-08.json",
    "scripts/structure.py", "scripts/native_colour.py",
    "scripts/crests.py", "scripts/botany.py", "scripts/paint.py",
    "scripts/remix.py", "scripts/make_recipe.py", "references/collection-shapes.json",
    "references/remix.md", "references/make_recipe.md", "references/collection.md",
    *(f"references/collection/{i:02}.json" for i in range(1, 55)),
}
SKIP = {"__pycache__", "node_modules", "venv", "Thumbs.db", "desktop.ini"}


def linked(path):
    """Also reject Windows junctions on Python versions without is_junction."""
    if path.is_symlink():
        return True
    if os.name == "nt" and path.exists():
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def inventory(source):
    def collect(path):
        if linked(path):
            raise ValueError(f"技能包内有链接，请改用完整的仓库 ZIP。{path.name}")
        if path.is_dir():
            for item in sorted(path.iterdir()):
                if item.name.startswith(".") or item.name in SKIP or item.suffix in (".pyc", ".pyo"):
                    continue
                yield from collect(item)
        elif path.is_file():
            yield path.relative_to(source)
        else:
            raise ValueError(f"技能包缺少普通文件或目录 {path.name}。请先完整解压仓库。")

    if linked(source.parent) or linked(source):
        raise ValueError("请从完整解压的技能目录安装，不能使用链接。")
    files = [f for name in ("SKILL.md", *FOLDERS) for f in collect(source / name)]
    missing = REQUIRED - {f.as_posix() for f in files}
    if missing:
        raise ValueError("技能包不完整，缺少 " + "、".join(sorted(missing)))
    return files


def install(source, parent):
    files = inventory(source)
    target = parent / NAME
    if target.resolve().is_relative_to(source.resolve()):
        raise ValueError("请在技能源码目录之外选择安装位置。")
    if linked(parent) or linked(target) or target.exists():
        raise ValueError(f"目标已存在或为链接，未覆盖任何文件。请检查 {target}")
    parent.mkdir(parents=True, exist_ok=True)
    # An exclusive mkdir also protects against a second simultaneous installer.
    target.mkdir()
    try:
        for rel in files:
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / rel, dest, follow_symlinks=False)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def executable(names, candidates):
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return "未找到，可在制作时指定程序路径"


def package(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "当前 Python 环境未安装"


def diagnose(parent):
    print(f"技能包检查通过，共 {len(inventory(SOURCE))} 个文件。未执行安装。")
    target = parent / NAME
    status = "已存在或为链接，安装时会保留" if linked(parent) or linked(target) or target.exists() else "尚未安装"
    print(f"目标目录  {target}（{status}）")
    print("Python  " + sys.version.split()[0])
    blender = [Path("/Applications/Blender.app/Contents/MacOS/Blender")]
    studio = [Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio")]
    if os.name == "nt":
        apps = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        blender += sorted(apps.glob("Blender Foundation/Blender */blender.exe"), reverse=True)
        studio.append(apps / "Bambu Studio" / "bambu-studio.exe")
    print("渲染与网格检查  Blender  " + executable(("blender",), blender))
    print("切片  Bambu Studio  " + executable(("bambu-studio", "BambuStudio"), studio))
    print("无 AMS 榫接检查  NumPy " + package("numpy") + "，Manifold3D " + package("manifold3d"))
    print("可选批量导图  Node.js  " + (shutil.which("node") or "未找到"))
    configured = os.environ.get("PLAYWRIGHT_MODULE")
    scripts = target / "scripts"
    paths = [Path(configured).expanduser()] if configured else [
        path / "node_modules/playwright" for path in (scripts, *scripts.parents)
    ]
    module = next((str(p) for p in paths if (p / "package.json").is_file() or p.is_file()), None)
    print("可选批量导图  Playwright  " + (module or "未找到，可设置 PLAYWRIGHT_MODULE"))
    print("仅检查常见路径与包信息。未启动程序、验证浏览器、切片或连接打印机。")


def main():
    parser = argparse.ArgumentParser(description="离线安装 Wandwright 到 Codex 的技能目录")
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills",
                        help="安装父目录，默认 ~/.agents/skills")
    parser.add_argument("--check-only", action="store_true", help="仅检查技能包与本机依赖，无需安装")
    args = parser.parse_args()
    try:
        if sys.version_info < (3, 10):
            raise ValueError("请使用 Python 3.10 或更新版本。")
        parent = args.dest.expanduser().absolute()
        if args.check_only:
            diagnose(parent)
        else:
            target = install(SOURCE, parent)
            print(f"已安装到 {target}")
            print("在 Codex 的新对话中输入 $wandwright。若暂未显示，请重启 Codex。")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"未完成操作。{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
