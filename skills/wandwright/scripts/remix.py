#!/usr/bin/env python3
"""Recombine wand designs without modifying the originals. No external dependencies."""
import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from finial import TERMINALS
from form import checked, place, ramp, spline, surface, verify
from paint import JOINTS

COLLECTION = Path(__file__).resolve().parents[1] / "references" / "collection"
CARVED = ("tracery", "meridian", "laurel")
LEFT, RIGHT = .43, .50


def load_design(source):
    """Accept a local JSON path, an integer, or a zero-padded collection ID."""
    if re.fullmatch(r"[0-9]+", str(source)):
        index = int(source)
        if not 1 <= index <= 54:
            raise ValueError("款号范围为 01 到 54")
        path = COLLECTION / f"{index:02}.json"
    else:
        path = Path(source)
    data = json.loads(path.read_text(encoding="utf-8"))
    if type(data) is not dict:
        raise ValueError("需要一份设计 JSON 对象")
    checked(data)
    return data


def _limit(name, x, lo, hi):
    if type(x) not in (int, float) or not lo <= x <= hi:
        raise ValueError(f"{name} 范围为 {lo} 到 {hi}")


def _clip_layers(layers, lo, hi):
    """Trim a relief at the splice without changing the local helical pitch."""
    for row in layers:
        a, b, kind, count, turns, depth, phase = row
        start, stop = max(a, lo), min(b, hi)
        if start == a and stop == b:
            yield row
        elif stop >= start + .01:
            angle = phase + 360*turns*(start-a)/(b-a)
            yield [start, stop, kind, count, turns*(stop-start)/(b-a),
                   depth, (angle+180) % 360-180]


def _prune(rows):
    """Remove the least disruptive interior point if the loft exceeds 48 rows."""
    while len(rows) > 48:
        def loss(i):
            a, b, c = rows[i-1:i+2]
            t = (b[0]-a[0])/(c[0]-a[0])
            weights = (1, 1, 1.7, .03, 1, 1)
            return sum(((y-x-t*(z-x))*w)**2
                       for x,y,z,w in zip(a[1:], b[1:], c[1:], weights))
        choices = [i for i in range(2, len(rows)-1)
                   if rows[i][0] > .02 and not LEFT <= rows[i][0] <= RIGHT]
        if not choices:
            raise ValueError("截面过密，请先精简底稿或杖身的截面")
        del rows[min(choices, key=loss)]


def _splice(base, donor):
    if base == donor:
        return base
    a, b = base["stations"], donor["stations"]
    curves = [[spline([(row[0], row[j]) for row in rows]) for j in range(1, 7)]
              for rows in (a, b)]
    # Rotating a superellipse by 180 degrees gives the same cross section.
    # Pick an equivalent orientation that avoids a gratuitous twist.
    target = curves[0][3](LEFT) - curves[1][3](RIGHT)
    shift = min((k*180 for k in range(-8, 9)
                 if all(-720 <= row[4]+k*180 <= 720 for row in b)),
                key=lambda d: abs(d-target))
    rows = [row for row in a if row[0] < LEFT-.003]
    for i in range(7):
        u = LEFT + (RIGHT-LEFT)*i/6
        t = ramp(LEFT, RIGHT, u)
        row = [u]
        for j, (f, g) in enumerate(zip(*curves)):
            row.append(round((1-t)*f(u) + t*(g(u)+(shift if j == 3 else 0)), 7))
        rows.append(row)
    for row in b:
        if row[0] > RIGHT+.003:
            item = list(row)
            item[4] += shift
            rows.append(item)
    _prune(rows)
    layers = [*_clip_layers(base["layers"], 0., .47),
              *_clip_layers(donor["layers"], .46, 1.)]
    if len(layers) > 12:
        raise ValueError("拼接后的浮雕超过 12 层，请先精简两份设计的 loft.layers")
    return {"stations": rows, "layers": layers}


def _fit(p):
    """Move the shoulder the smallest distance needed for a shortened body."""
    length = p["length"]
    minimum = (p["band"]+40.01+p["crown"]/2)/length
    if minimum > .39:
        raise ValueError("长度不足以保留握柄和杖肩，请增加长度或缩短 crown")
    if p["shoulder"] < minimum:
        p["shoulder"] = math.ceil(minimum*1e7)/1e7
    p["reach"] = max(p["reach"], p["shoulder"]+(24.01+p["crown"]/2)/length)


def remix(base: dict, *, shaft=None, paint=None, colors=None, length=None,
          grip=1., bend=None, curve=None, section=None, crest=None, finial=None,
          relief=1., carve=None):
    """Return an independent JSON-compatible design. The inputs stay unchanged."""
    if type(base) is not dict:
        raise ValueError("底稿必须为设计对象")
    original = checked(base)
    p = deepcopy(original)
    loft = p["loft"] is not None
    if shaft is not None:
        if type(shaft) is not dict:
            raise ValueError("杖身必须来自另一份设计对象")
        donor = checked(deepcopy(shaft))
        if loft != (donor["loft"] is not None):
            raise ValueError("不能交叉拼接自由放样与原生握柄，请选择同类杖身")
        if loft:
            p["loft"] = _splice(p["loft"], donor["loft"])
        for key in ("curve", "bend", "section", "reach", "shaft_turns", "tip"):
            p[key] = donor[key]
    if carve is not None:
        # Edit a relief layer on the assembled loft, never a colour overlay.
        slots={"count":3, "turns":4, "depth":5, "phase":6}
        if (not loft or type(carve) is not dict or type(carve.get("layer")) is not int
                or not 0<=carve["layer"]<len(p["loft"]["layers"]) or len(carve)<2
                or set(carve)-{"layer"}-slots.keys()):
            raise ValueError("指定一层现有浮雕，再修改实际的数量、旋转、深度或朝向")
        row=p["loft"]["layers"][carve["layer"]]
        for key,slot in slots.items():
            if key in carve:
                _limit(key,carve[key],*{"count":(1,16),"turns":(-6,6),
                                        "depth":(-2.2,2.2),"phase":(-360,360)}[key])
                row[slot]=carve[key]
    if length is not None:
        _limit("length", length, 250, 330)
        p["length"] = length
    if p["motif"] in CARVED and (p["length"] != original["length"]
                                  or p["reach"] != original["reach"]):
        _fit(p)
    if paint is not None:
        if not isinstance(paint, dict):
            raise ValueError("paint 必须是含 style 的对象")
        p["paint"] = deepcopy(paint)
    if colors is not None:
        p["colors"] = deepcopy(colors)
    _limit("grip", grip, .85, 1.15)
    _limit("relief", relief, .5, 1.5)
    if grip != 1:
        p["grip_scale"] = round(p["grip_scale"]*grip, 8)
    if relief != 1:
        if loft:
            for row in p["loft"]["layers"]:
                row[5] = round(row[5]*relief, 8)
        else:
            p["relief"] = round(p["relief"]*relief, 8)
    if section is not None:
        p["section"] = section
    if curve is not None:
        p["curve"] = curve
        if bend is None:
            p["bend"] = 0 if curve == "straight" else p["bend"] or 3.
    if bend is not None:
        _limit("bend", bend, 0, 10)
        p["bend"] = bend
        if curve is None:
            if not bend:
                p["curve"] = "straight"
            elif p["curve"] == "straight":
                p["curve"] = "arc"
    if finial is not None and finial != p["finial"]:
        if loft:
            raise ValueError("自由放样不能安装原生饰冠，请选择原生握柄")
        p["finial"] = finial
        if finial != "native":
            p["eye"] = 0.
        else:
            p["crest"] = 1.
    if crest is not None:
        if p["finial"] == "native" and crest != p["crest"]:
            raise ValueError("饰冠大小 crest 仅适用于带接枝饰冠的原生握柄")
        p["crest"] = crest
    checked(p)
    # Retain the original omission of any optional defaults, even for a sparse
    # user design. This also keeps no-op exports byte-equivalent as JSON values.
    out = deepcopy(base)
    for key, value in p.items():
        if value != original[key]:
            out[key] = value
    return out


def verify_design(spec, model="P1S"):
    p = checked(spec)
    vertices, faces, colors = surface(p)
    placed, _, box = place(vertices, model, p["tilt"])
    genus = int(p["motif"] in CARVED and p["eye"] > 0)
    audit = verify(placed, faces, colors, len(p["colors"]), genus)
    if audit["contact_mm2"] <= 6:
        raise ValueError("首层接地不足，请调整尾端及倾角")
    return dict(audit, model=model, envelope_mm=box)


def _paint(args, base):
    if args.paint in JOINTS:
        if args.feature or args.width is not None:
            raise ValueError("实体接缝不接受雕刻选择或纹宽")
        return {"style":args.paint}
    if args.paint is None and not args.feature and args.width is None:
        return None
    rule=base.get("paint") or {}
    parts=args.feature or rule.get("features")
    if not parts:
        raise ValueError("请先用 --feature 指定底稿上的结构")
    return dict(style="structure",features=parts,
                width=rule.get("width",.56) if args.width is None else args.width)


RECIPE_KEYS = frozenset(("base", "shaft", "paint", "colors", "length", "grip",
                         "bend", "curve", "section", "crest", "carve"))


def from_recipe(recipe):
    """Load a web recipe. All references are catalogue IDs, never user paths."""
    if (type(recipe) is not dict or "base" not in recipe
            or not recipe.keys() <= RECIPE_KEYS):
        raise ValueError("配方必须包含 base，且只能使用 "+", ".join(sorted(RECIPE_KEYS)))
    for key, value in recipe.items():
        if key in ("base", "shaft"):
            if type(value) is not str or not re.fullmatch(r"0[1-9]|[1-4][0-9]|5[0-4]", value):
                raise ValueError(f"配方中的 {key} 只接受两位款号 01 到 54")
        elif key in ("curve", "section"):
            if type(value) is not str:
                raise ValueError(f"{key} 必须是文字选项")
        elif key=="carve":
            if type(value) is not dict:
                raise ValueError("carve 必须是雕刻参数对象")
        elif key in ("paint", "colors"):
            if type(value) is not (dict if key == "paint" else list):
                raise ValueError("paint 必须为分色对象，colors 必须为颜色数组")
        elif type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{key} 必须是有限数值")
    options = dict(recipe)
    base = load_design(options.pop("base"))
    if "shaft" in options:
        options["shaft"] = load_design(options["shaft"])
    return remix(base, **options)


def _no_duplicates(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("配方中有重复字段")
    return obj


def _from_args(args):
    if args.recipe is not None:
        reserved = {"recipe", "output", "check", "model"}
        if any(v is not None for k, v in vars(args).items() if k not in reserved):
            raise ValueError("--recipe 不能与底稿或其他造型覆盖选项混用")
        return from_recipe(json.loads(args.recipe.read_text(encoding="utf-8"),
                                      object_pairs_hook=_no_duplicates))
    if args.base is None:
        raise ValueError("请指定底稿或 --recipe 配方.json")
    base = load_design(args.base)
    colors = args.colors
    if colors and len(colors) == 1 and not colors[0].startswith("#"):
        colors = load_design(colors[0])["colors"]
    changes={k:getattr(args,k) for k in ("layer","count","turns","phase","depth")
             if getattr(args,k) is not None}
    return remix(base, carve=changes or None, shaft=load_design(args.shaft) if args.shaft else None,
                 paint=_paint(args, base), colors=colors, length=args.length,
                 grip=1. if args.grip is None else args.grip,
                 bend=args.bend, curve=args.curve, section=args.section,
                 crest=args.crest, finial=args.finial,
                 relief=1. if args.relief is None else args.relief)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-r", "--recipe", type=Path, help="Local web recipe using only catalogue IDs")
    parser.add_argument("base", nargs="?", help="Collection ID or local design JSON")
    parser.add_argument("output", type=Path, help="New design JSON")
    parser.add_argument("--shaft", help="Collection ID or design JSON of the same type")
    parser.add_argument("--paint", choices=("structure", *JOINTS), help="Select geometry or an assembly seam")
    parser.add_argument("--feature", action="append", help="Target a real feature, repeat once for a second part")
    parser.add_argument("--colors", nargs="+", help="Collection ID, design JSON, or #RRGGBB values")
    parser.add_argument("--layer", type=int, help="Index of the actual loft layer to edit, starting at 0")
    parser.add_argument("--count", type=int, help="Number of physical relief elements on that layer")
    for name in ("length", "grip", "bend", "crest", "relief", "width", "turns", "phase", "depth"):
        parser.add_argument("--"+name, type=float)
    parser.add_argument("--finial", choices=("native", *TERMINALS))
    parser.add_argument("--curve", choices=("straight", "arc", "wave", "crook", "helix"))
    parser.add_argument("--section", choices=("round", "triad", "diamond", "nodes", "reed"))
    parser.add_argument("--check", action="store_true", help="Validate the actual print mesh")
    parser.add_argument("--model", choices=("P1S", "X1C", "H2C", "A1"), default="P1S")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("输出文件已存在，请换一个新文件名")
        design = _from_args(args)
        if args.check:
            print(json.dumps(verify_design(design, args.model), ensure_ascii=False))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(design, out, ensure_ascii=False, allow_nan=False, indent=2)
            out.write("\n")
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
