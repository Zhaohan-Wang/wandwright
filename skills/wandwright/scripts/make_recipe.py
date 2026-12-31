#!/usr/bin/env python3
"""Build locally checked, editable Bambu Studio projects from a downloaded recipe."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
import remix
from paint import JOINTS
from print_options import MODELS, diagnostics, info

HERE = Path(__file__).resolve().parent


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("recipe", type=Path, help="Downloaded recipe JSON")
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--model", choices=tuple(MODELS), required=True)
    parser.add_argument("--no-ams", action="store_true",
                        help="Separate single-colour plates for rings/slant designs only")
    parser.add_argument("--studio", type=Path, help="Local Bambu Studio executable")
    parser.add_argument("--blender", type=Path, help="Local Blender executable")
    return parser.parse_args(argv)


def read_recipe(path, no_ams=False):
    recipe = json.loads(path.read_text(encoding="utf-8-sig"),
                        object_pairs_hook=remix._no_duplicates)
    design = remix.from_recipe(recipe)
    if no_ams:
        style = (design.get("paint") or {}).get("style")
        if style not in JOINTS or len(design["colors"]) not in (2, 3):
            raise ValueError("无 AMS 只支持已设为 rings 或 slant 的双色或三色配方。"
                             "当前设计不能按现有色界拆件，未更改配方。")
    return design


def executable(option, specified):
    """An explicit path takes priority. Never use paths supplied inside JSON."""
    if option == "studio":
        names = ("bambu-studio", "BambuStudio", "bambu-studio-bin")
        binary = "BambuStudio"
    else:
        names = ("blender",)
        binary = "Blender"
    if specified is not None:
        paths = [specified.expanduser()]
    else:
        paths = [Path(p) for name in names if (p := shutil.which(name))]
        paths += [Path("/Applications") / f"{binary}.app",
                  Path.home() / "Applications" / f"{binary}.app"]
    for path in paths:
        if path.is_dir() and path.suffix == ".app":
            path = path / "Contents" / "MacOS" / ("blender" if option == "blender" else binary)
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve(strict=True)
    raise FileNotFoundError(f"找不到可运行的 {binary}，请用 --{option} 提供本机可执行文件路径")


def run_logged(command, directory, label):
    log = directory / (label + ".log")
    print(f"运行 {label}，日志保存在 {log}", flush=True)
    with log.open("xb") as output:
        result = subprocess.run([str(x) for x in command], cwd=directory,
                                stdout=output, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        tail = log.read_text(encoding="utf-8", errors="replace")[-750:].strip()
        raise RuntimeError(f"{label} 检查失败，详见 {log}\n{tail}")
    return log


def _check_report(row):
    if not row["sliced"] or row.get("warning") or row["seconds"] <= 0 or row["grams"] <= 0:
        raise ValueError("未得到可用的本地切片报告")
    return diagnostics(row)


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def whole(spec, work, model, studio, blender, colors):
    project = work / f"Wand-{model}-AMS.3mf"
    cache = work / "ams"
    run_logged([sys.executable, "-B", HERE/"forge.py", spec, "--model", model,
                "--studio", studio, "--work", cache, "--out", project], work, "forge")
    reports = list(cache.glob("wand-*/check.json"))
    if len(reports) != 1:
        raise ValueError("本次切片应生成一份整杖检查报告")
    row = json.loads(reports[0].read_text(encoding="utf-8"))
    codes = _check_report(row)
    if (row["model"] != model or not row["closed"] or row["shells"] != 1
            or len(row["main_grams_by_color"]) != len(colors)
            or _digest(project) != _digest(reports[0].with_name("proof.3mf"))):
        raise ValueError("整杖与本次检查的机型、网格、色数或工程文件不一致")
    info(project.read_bytes(), model, colors)
    log = run_logged([blender, "-b", "-t", "4", "--factory-startup",
                      "--python-exit-code", "1", "-P", HERE/"inspect_mesh.py",
                      "--", project], work, "mesh")
    if '"non_adjacent_intersections": 0' not in log.read_text(errors="replace"):
        raise ValueError("未确认整杖无非相邻面自交，请检查 mesh.log")
    return [project], None, codes


def separate(spec, work, model, studio, blender, colors):
    # joinery runs inspect_mesh.py and forge.slice_check for every plate.
    cache = work / "joints"
    run_logged([sys.executable, "-B", HERE/"joinery.py", spec, "--model", model,
                "--out", cache, "--studio", studio, "--blender", blender], work, "joinery")
    folder = cache / model
    report = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    if (report["model"] != model or report["design_sha256"] != _digest(spec)
            or len(report["joints"]) != 3 or len(report["overlaps_mm3"]) != 6
            or any(abs(x) >= 1e-5 for x in report["overlaps_mm3"])
            or len(report["files"]) != len(colors)):
        raise ValueError("装配清单与本次配方不一致，或尚未排除零件干涉")
    files, codes = [], set()
    notes = [report["description"][lang] for lang in ("zh", "en")]
    for i, row in enumerate(report["files"]):
        codes.update(_check_report(row))
        project = folder / f"Wand-{model}-NoAMS-{i+1}.3mf"
        if (row["file"] != project.name or row["sha256"] != _digest(project)
                or row["color"] != i or row["hex"] != colors[i]
                or not row["surface_checked"] or row["socket_support_hits"] != 0
                or row["slicer_filament_changes"] != 0):
            raise ValueError(f"第 {i+1} 盘工程、网格、卯眼或单色检查未通过")
        info(project.read_bytes(), model, [colors[i]])
        files.append(project)
        notes.append(f"{project.name}  ·  {colors[i]}  ·  "
                     f"{row['parts']['zh']} / {row['parts']['en']}")
    return files, "\n\n".join(notes) + "\n", sorted(codes)


def build(args):
    root = args.output.expanduser().absolute()
    if root.exists() or root.is_symlink():
        raise FileExistsError("输出目录已存在，请指定尚未创建的目录")
    design = read_recipe(args.recipe.expanduser(), args.no_ams)
    studio = executable("studio", args.studio)
    blender = executable("blender", args.blender)
    root.mkdir(parents=True, exist_ok=False)
    work = (root / "work").resolve()
    work.mkdir()
    spec = work / "design.json"
    spec.write_text(json.dumps(design, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                    encoding="utf-8")
    job = separate if args.no_ams else whole
    files, notes, codes = job(spec, work, args.model, studio, blender, design["colors"])
    # Promote a closed list of files only after all mesh and slicer checks pass.
    stage = work / "verified"
    stage.mkdir()
    for project in files:
        shutil.copyfile(project, stage / project.name)
    if notes:
        (stage/"Assembly.txt").write_text(notes, encoding="utf-8")
    if codes:
        warning = "Bambu Studio 原厂模板诊断 " + ", ".join(codes) + "，请在打印前复核切片预览。"
        print(warning, file=sys.stderr)
        (stage/"Diagnostics.txt").write_text(warning+"\n", encoding="utf-8")
    ready = root / "print"
    stage.rename(ready)
    return ready


def main(argv=None):
    args = parse_args(argv)
    try:
        ready = build(args)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, OverflowError,
            zipfile.BadZipFile) as exc:
        raise SystemExit(f"制杖未完成，{exc}") from exc
    print(f"可复切工程位于 {ready}。已本地切片，未向打印机发送任务，尚未实机试打。")


if __name__ == "__main__":
    main()
