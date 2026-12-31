"""Compare real mesh sections in a common build pose. No external packages."""
import argparse
from bisect import bisect_right
from itertools import chain
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from form import checked, surface

REGIONS = ("杖尾", "握柄", "杖肩", "杖身")
COUNT = 16
VERSION = 1


def section(points):
    """Y/Z spans, centre and interdecile radial variation, in millimetres."""
    if len(points) < 8:
        raise ValueError("模型截面不完整")
    ys, zs = zip(*points)
    y0, y1, z0, z1 = min(ys), max(ys), min(zs), max(zs)
    cy, cz = (y0+y1)/2, (z0+z1)/2
    radii = sorted(math.hypot(y-cy, z-cz) for y, z in points)
    k = len(radii)//10
    return [round(v, 3) for v in (y1-y0, z1-z0, cy, cz, radii[-1-k]-radii[k])]


def signature(spec):
    if not isinstance(spec, dict):
        raise ValueError("请提供单根魔杖的造型 JSON")
    # Compare at equal scale and seam tilt. The longest supported length
    # preserves clearance around the sloped joints of shorter designs.
    form = {k: v for k, v in spec.items() if k != "camera"}
    p = dict(checked(form), length=330., tilt=45, colors=["#000000", "#FFFFFF"])
    if p.get("loft") and len(spec.get("colors", []))==1:
        # A continuous freehand loft has no sloped colour cuts.
        p["colors"]=["#000000"]
    vertices, faces, _ = surface(checked(p))
    mid = p["length"] * p["shoulder"]
    carved = p["motif"] in ("tracery", "meridian", "laurel")
    half = p["crown"]/2 if carved else 13.
    band = p["band"] if carved else 32.
    spans = [(1., 30.), (band+4., mid-half-4.), (mid-half, mid+half),
             (mid+half+7., p["length"]-6.)]
    cuts = [lo+(hi-lo)*(i+.5)/COUNT for lo, hi in spans for i in range(COUNT)]
    sections = [[] for _ in cuts]
    # Each edge of a consistently wound closed mesh occurs once in the
    # increasing-X direction. Half-open intervals avoid counting endpoints twice.
    for a, b, c in faces:
        for i, j in ((a, b), (b, c), (c, a)):
            x, y, z = vertices[i]
            u, v, w = vertices[j]
            if u <= x:
                continue
            k = bisect_right(cuts, x)
            while k < len(cuts) and cuts[k] <= u:
                t = (cuts[k]-x)/(u-x)
                sections[k].append((y+t*(v-y), z+t*(w-z)))
                k += 1
    rows = [section(s) for s in sections]
    # Euler characteristic for form.py's single closed triangular surface.
    # Its only handle, if present, passes through the pommel.
    holes = 1 - (2*len(vertices)-len(faces))//4
    shape = {"holes": holes, "zones": [rows[i:i+COUNT] for i in range(0, len(rows), COUNT)]}
    if not valid_shape(shape):
        raise ValueError("模型的拓扑或截面超出支持范围")
    return shape


def compare(a, b):
    changed = []
    for i, (aa, bb) in enumerate(zip(a["zones"], b["zones"])):
        span, centre, relief = (1.25, 1., .55) if i != 3 else (.85, .85, .43)
        hits = 0
        for left, right in zip(aa, bb):
            w, h, y, z, r = [abs(x-t) for x, t in zip(left, right)]
            if max(w/span, h/span, math.hypot(y, z)/centre, r/relief) >= 1:
                hits += 1
        if hits >= 6 or (i == 0 and a["holes"] != b["holes"]):
            changed.append(REGIONS[i])
    return changed


def valid_shape(shape):
    return (isinstance(shape, dict) and set(shape) == {"holes", "zones"}
            and type(shape["holes"]) is int and shape["holes"] in (0, 1)
            and isinstance(shape["zones"], list) and len(shape["zones"]) == 4
            and all(isinstance(z, list) and len(z) == COUNT and
                    all(isinstance(row, list) and len(row) == 5 and
                        all(type(x) in (float, int) and math.isfinite(x) for x in row)
                        for row in z) for z in shape["zones"]))


def load_catalog(path):
    if not path or not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not (isinstance(data, dict) and set(data) == {"version", "shapes"}
            and type(data["version"]) is int and data["version"] == VERSION
            and isinstance(data["shapes"], list)
            and all(valid_shape(s) for s in data["shapes"])):
        raise ValueError("轮廓库格式或版本不符，原文件保留")
    return data["shapes"]


def save_catalog(path, shapes):
    path.parent.mkdir(parents=True, exist_ok=True)
    f = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False)
    tmp = Path(f.name)
    try:
        with f:
            json.dump({"version": VERSION, "shapes": shapes}, f, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="按四个区域复核造型，比较所有候选与本地记录")
    parser.add_argument("specs", nargs="+", type=Path, metavar="SPEC")
    parser.add_argument("--catalog", type=Path, help="本地轮廓库 JSON")
    parser.add_argument("--studies", action="store_true", help="同时对照随附的十五份参考轮廓")
    parser.add_argument("--collection", action="store_true", help="同时对照随附图谱中的 54 根轮廓")
    parser.add_argument("--record", action="store_true", help="全部通过后仅登记首根")
    args = parser.parse_args(argv)
    if args.catalog is None and (args.record or (not (args.studies or args.collection) and len(args.specs) < 2)):
        parser.error("单根复核或登记时请指定 --catalog 路径")
    try:
        candidates = [signature(json.loads(p.read_text(encoding="utf-8"))) for p in args.specs]
        records = load_catalog(args.catalog)
        template = Path(__file__).resolve().parents[1] / "references" / "baseline.json"
        studies = load_catalog(template) if args.studies else []
        if args.studies and len(studies)!=15:
            raise ValueError("参考轮廓不完整")
        atlas = template.with_name("collection-shapes.json")
        collection = load_catalog(atlas) if args.collection else []
        if args.collection and len(collection) != 54:
            raise ValueError("图谱轮廓不完整")
        if args.record and args.catalog.resolve() in (template, atlas):
            raise ValueError("请使用独立的本地轮廓库")
        pairs = list(enumerate(candidates, 1))
        passed = True
        for i, a in pairs:
            peers = (("候选", j, b) for j, b in pairs[i:])
            prior = (("记录", j, b) for j, b in enumerate(records, 1))
            bundled = (("习作", j, b) for j, b in enumerate(studies, 1))
            designs = (("图谱", f"{j:02}", b) for j, b in enumerate(collection, 1))
            for label, j, b in chain(peers, prior, bundled, designs):
                changed = compare(a, b)
                ok = len(changed) >= 2
                passed &= ok
                if not ok or label == "候选":
                    print(f"候选 {i} 与{label} {j} 显著差异区域为{'、'.join(changed) or '无'}")
        if not passed:
            print("造型相近，请重新设计至少两个区域，再复核。", file=sys.stderr)
            return 1
        if args.record:
            save_catalog(args.catalog, records + candidates[:1])
            print("已登记首根的匿名轮廓。")
        print(f"复核完成，共 {len(pairs)} 个候选、{len(records)} 条既有记录、{len(studies)} 份习作、{len(collection)} 款图谱。")
        return 0
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        print(f"无法完成复核，{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
