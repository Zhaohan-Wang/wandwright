#!/usr/bin/env python3
"""Turn a numeric sketch brief into three carved wands and an independent free loft."""
import argparse
import json
import math
from pathlib import Path
import random
import secrets
import sys

sys.dont_write_bytecode = True
from form import checked

AXES = ("openness", "angularity", "rhythm", "symmetry", "weight")
# Affinities along the five axes, not complete sets of geometry parameters.
# A missing affinity leaves that decision independent of the corresponding axis.
HANDLES = {
    "classic":  (.43, .32, .55, .80, .54),
    "lyre":     (.95, .35, .31, .92, .21),
    "spindle":  (.12, .43, .35, .85, .24),
    "prism":    (.21, .97, .35, .96, .61),
    "briar":    (.36, .07, .63, .11, .67),
    "drake":    (.57, .88, .69, .13, .78),
    "spire":    (.46, .67, .97, .90, .83),
}
LINES = {
    "straight": (.21, .83, .18, .99, None),
    "arc":      (.76, .09, .24, .74, None),
    "wave":     (.72, .37, .86, .64, None),
    "crook":    (.33, .78, .43, .16, None),
    "helix":    (.65, .42, .79, .19, None),
}
SECTIONS = {
    "round":   (None, .05, .11, .83, .28),
    "triad":   (None, .75, .39, .29, .34),
    "diamond": (None, .96, .29, .93, .67),
    "nodes":   (None, .15, .78, .36, .84),
    "reed":    (None, .56, .88, .81, .48),
}
MOTIFS = {
    "tracery":  (.39, .58, .92, .79, None),
    "laurel":   (.56, .13, .49, .32, None),
    "meridian": (.71, .75, .13, .86, None),
}
# The three proposals put colour in different places. Within each group,
# prefer a pattern whose geometry matches the same axes as the underlying form.
PAINTS = (
    {  # Long lines in the palm, between cuff and collar.
        "flute":   (.66, .68, .13, .92, .31),
        "vine":    (.78, .12, .52, .18, .46),
        "braid":   (.50, .35, .87, .86, .63),
        "lattice": (.36, .92, .86, .81, .48),
        "scale":   (.18, .45, .77, .32, .91),
    },
    {  # A compact accent at the butt, clear of the tail window.
        "pearl":   (.47, .12, .17, .90, .65),
        "leaf":    (.75, .19, .47, .45, .28),
        "wave":    (.65, .36, .78, .16, .55),
        "key":     (.21, .92, .80, .81, .76),
        "star":    (.43, .87, .36, .69, .27),
    },
    {  # A flared termination reaching past the shoulder.
        "petal":   (.85, .11, .46, .71, .49),
        "arches":  (.28, .35, .26, .91, .72),
        "flame":   (.61, .51, .74, .09, .44),
        "crown":   (.41, .95, .77, .84, .70),
    },
)


def prepare(brief):
    keys = {*AXES, "length", "colors"}
    if type(brief) is not dict or not keys <= brief.keys() <= keys | {"seed"}:
        raise ValueError("Expected length, colors, the five shape axes and optional seed only")
    for key in AXES:
        if type(brief[key]) not in (int, float) or not 0 <= brief[key] <= 1:
            raise ValueError(f"{key} must be a number in [0, 1]")
    checked({"colors": brief["colors"], "length": brief["length"]})
    if len(brief["colors"]) < 2:
        raise ValueError("Choose two or three distinct colors for keyed joints")
    replay = dict(brief)
    if "seed" not in replay:
        replay["seed"] = secrets.randbits(64)
    if type(replay["seed"]) is not int or not 0 <= replay["seed"] < 2**64:
        raise ValueError("Use an unsigned 64-bit integer seed")
    return replay


def rank(options, axes):
    def cost(name):
        return sum((value - goal)**2 for value, goal in zip(axes, options[name])
                   if goal is not None)
    return sorted(options, key=cost)


def pattern(design, axes, index):
    opening, edge, rhythm, symmetry, weight = axes
    length = design["length"]
    band = design["band"]
    shoulder = length*design["shoulder"]
    a = shoulder - design["crown"]/2
    h = shoulder + design["crown"]/2
    intervals = (
        (band+3+3*opening, a-3-2*opening),
        (25 if design["eye"] else 5+7*opening, band-3),
        (a+2+3*edge, h+9+22*opening),
    )
    start, stop = intervals[index]
    style = rank(PAINTS[index], axes)[0]
    # Follow the grip's handedness, but keep emblems nearly untwisted.
    turns = design["twist"]*(1.25, .18, .65)[index]
    return dict(style=style, start=round(start/length, 6), stop=round(stop/length, 6),
                repeat=round(2.5+3*rhythm+(.5, -.4, .8)[index]),
                turns=round(turns, 4), phase=round(design["phase"]+30*(1-symmetry), 3),
                width=round(.42+.16*weight-.10*opening+(.02, .08, -.02)[index], 3),
                rim=round(1.3+.8*weight, 3) if len(design["colors"]) == 3 else 0)


def compose(brief, *, no_ams=False):
    b = prepare(brief)
    axes = tuple(b[k] for k in AXES)
    opening, edge, rhythm, symmetry, weight = axes
    length = b["length"]
    rng = random.Random(b["seed"])
    handles, lines, sections, motifs = [rank(table, axes) for table in
                                        (HANDLES, LINES, SECTIONS, MOTIFS)]
    designs = []
    # Vary the way an intention is expressed: in the silhouette, in the shaft,
    # or at the collar. Randomness only affects small continuous adjustments.
    for i, emphasis in enumerate((0, -1, 1)):
        style, curve = handles[i], lines[i]
        section, motif = sections[i], motifs[i]

        def vary(center, radius):
            return round(center + rng.uniform(-radius, radius), 3)

        # B is the cuff. A and H flank the collar.
        # Short shafts need a shorter collar, not a uniformly scaled joint.
        short = length < 265
        band = vary(39.6 + .45*weight + .28*emphasis, .15)
        crown = vary((23 if short else 25) + 2.3*weight + 1.35*emphasis, .32)
        if style == "lyre":
            # The bridge flares sharply just above the socket. Give the first
            # bead more rise and spread its flare across a longer collar.
            crown = max(crown, 27.5 if short else 28.6)
        minimum = (band + 40.8 + crown/2) / length
        shoulder = max(minimum, vary(.337 + .026*weight + .010*emphasis, .003))
        shoulder = math.ceil(shoulder*100000) / 100000
        high = shoulder*length + crown/2
        reach = max(round((high + 25)/length, 4),
                    vary(.609 + .122*rhythm + .043*opening + .021*emphasis, .012))
        tilt = vary(40.1 + .65*weight, .35)
        diameter = vary(14.15 + 1.05*weight + .15*emphasis, .09)
        throat = vary(16.25 + 1.06*weight + .26*emphasis, .14)
        if style == "lyre":
            tilt += 3.25
            throat = max(17.1, throat)
        if style == "spindle":
            # Deep oval flutes approach the first socket from both sides.
            diameter = round(14.96 + .45*weight + .08*emphasis, 3)
        shear = 1.51 / math.tan(math.radians(tilt))
        if (shear*(diameter/2 + .5) >= band-23 or shear*throat/2 >= 21 or
                shoulder*length - crown/2 - band < 40 or length*reach < high+24):
            raise ValueError("Insufficient shear or seam clearance for this grip")

        pierced = opening >= (.48, .67, .29)[i]
        steps = round(3.2 + 1.9*rhythm + .52*emphasis)
        flow = 1 - symmetry
        direction = -1 if emphasis < 0 else 1
        design = dict(
            length=length, colors=list(b["colors"]), motif=motif, silhouette=style,
            curve=curve, section=section, shoulder=shoulder, tilt=tilt, reach=reach,
            band=band, crown=crown, diameter=diameter, throat=throat,
            bend=0 if curve == "straight" else vary(2.5 + 3.5*flow + .94*opening, .25),
            end=vary(18.35 + 2.2*weight + .49*emphasis, .24),
            tip=vary(4.85 + .8*weight + .09*emphasis, .08),
            eye=vary(5.15 + 2.35*opening, .22) if pierced else 0,
            eccentricity=vary(.065 + .43*flow, .045),
            relief=vary(.78 + .17*edge + .048*emphasis, .035),
            twist=direction*vary(.09 + .24*flow + .12*rhythm, .035),
            phase=vary(6 + 57*flow + 22*emphasis, 5),
            paths=steps, petals=round(4.7 + 2.55*rhythm + .53*emphasis),
            weave=round(1.35 + 1.31*rhythm + .29*emphasis),
            rest=vary(.70 + .19*opening, .04),
            shaft_turns=direction*vary(.24 + .72*rhythm + .21*flow, .056)
                        if direction > 0 else vary(-.08 - .15*rhythm, .035),
            seal_style="seed" if edge + .21*emphasis < .41 else "star",
            seal_points=2*round(2.52 + 1.64*rhythm + .42*emphasis))
        if style in ("lyre", "spindle"):
            design["relief"] = round(design["relief"]*.79, 3)
            design["eccentricity"] = round(design["eccentricity"]*.35, 3)
        design["paint"] = {"style": "rings"} if no_ams else pattern(design, axes, i)
        designs.append(checked(design))
    return designs


def free_loft(brief):
    """Build a fourth centreline and cross sections directly in millimetres."""
    b = prepare(brief)
    opening, edge, rhythm, symmetry, weight = (b[key] for key in AXES)
    length = b["length"]
    rng = random.Random(b["seed"])
    phase = rng.uniform(-7, 7)
    band = 39.8
    crown = (23 if length < 265 else 25) + 2*weight
    shoulder = max(.334 + .029*weight, (band + 42 + crown/2)/length)
    a = length*shoulder - crown/2
    h = a+crown
    r = 7.48 + .57*weight
    neck = 7.64 + .62*weight
    tip = 2.5 + .4*weight
    flow = 1-symmetry
    # The first two families use superellipses. The third uses a sequence
    # of unequal growth nodes along a gently displaced centreline.
    slab = edge >= .38 and symmetry + .45*edge >= .75
    keel = edge >= .38 and not slab
    exponent = (3.6 + 2.9*edge if slab else
                1.91 - .47*edge if keel else 2.03 + .38*symmetry)
    twist = 24 + 60*opening + 35*rhythm
    stations = []
    layers = []

    def station(x, y, z, power=2, roll=0, dy=0, dz=0):
        stations.append([round(x/length, 7),
                         *(round(v, 4) for v in (y, z, power, roll, dy, dz))])

    def layer(start, end, kind, count, turns, height, angle):
        layers.append([round(start/length, 7), round(end/length, 7), kind,
                       count, round(turns, 4), round(height, 4), round(angle, 3)])

    def bump(x, centre, width):
        return math.exp(-((x-centre)/width)**2)

    # Broad unbanded butt. Keep the first 3 mm centred, then flatten the
    # blade, fold the keel, or interleave two off-axis knots.
    station(0, 7.3 + weight, 8.95 + .35*weight)
    station(3, 8.6 + weight, 9.82 + .35*weight, (2+exponent)/2)
    for x in (7, 11, 15, 20, 25, 30, 34):
        t = x/band
        fade = math.sin(math.pi*t)**2
        if slab:
            y = r + (3.3 + 1.8*opening)*fade
            z = r - 1.65*fade
            roll = 35*t
        elif keel:
            y = r + 4.75*bump(t, .36, .25)
            z = r + 3.05*bump(t, .59, .23)
            roll = 69*t
        else:
            y = r + 3.8*bump(t, .32, .165) + 1.98*bump(t, .7, .11)
            z = r + 1.22*bump(t, .24, .18) + 2.45*bump(t, .57, .18)
            roll = -31*t
        station(x, y, z, 2+(exponent-2)*fade, roll+phase,
                flow*2.55*fade, flow*fade*math.cos(2*math.pi*t))
    station(band, r, r)
    # Maintain full stock behind each socket, then shape the thumb saddle.
    station(band+11, r+.35, r)
    for t in (.36, .47, .57, .68, .79, .88):
        wave = math.sin((t-.28)*math.pi/.72)**2
        nodes = math.sin((2+rhythm)*math.pi*t)**2
        y = r + wave*(2.05 if slab else 1.37 if keel else 2.55*nodes)
        z = r + wave*(-1.35 if slab else .96 if keel else 1.35-2*nodes)
        station(band+(a-band)*t, y, z, 2+(exponent-2)*wave,
                twist*wave*.55, 1.45*flow*wave, -.5*opening*wave)
    station(a, neck, neck)
    station(a+10, neck+.75, neck+.08, 2+.26*(exponent-2), phase)
    station(a+.68*crown, 7.48+.85*opening, 6.55, 2+.43*(exponent-2), 17)
    station(h, 5.56, 5.56)
    station(h+13, 5.34, 5.17)
    # Let the taper carry its own motion. The envelope and its first
    # derivative vanish at the socket end and at the rounded point.
    n = 11+round(5*rhythm)
    for i in range(1, n):
        t = i/n
        wave = math.sin(math.pi*t)**2
        angle = math.pi*(1.28+1.78*rhythm)*t
        width = tip + (5.34-tip)*(1-t)**1.22
        if slab:
            y, z = width + 1.58*wave, width - .6*wave
        elif keel:
            y, z = width + 1.15*wave, width + .55*wave
        else:
            y = width + 1.47*wave*math.sin(1.7*angle)**4
            z = width + 1.26*wave*math.cos(1.7*angle)**4
        station(h+13 + (length-h-13)*t, y, z, 2+(exponent-2)*wave,
                (twist*t+phase)*wave, (1+6*flow)*wave*math.sin(angle),
                (1.6+4.4*opening)*wave*math.cos(angle*.77))
    station(length, tip, tip)
    count = round(3 + rhythm*4)
    layer(4, band-4, "ribs" if slab else "petals" if keel else "bark",
          count, .12+.28*opening, .62+.24*weight, phase)
    layer(band+4, a-4, "runes" if slab else "scales" if keel else "braid",
          count, .1+.35*flow, .54+.19*rhythm, phase+28)
    layer(band+14, a-3, "cord", 2, -.32-.27*opening, -.39, phase)
    layer(a+3, h-3, "pits" if slab else "petals", count+1, .18, .52, phase)
    layer(h+14, h+.73*(length-h), "cord" if slab or keel else "bark",
          2+round(rhythm), .32+rhythm, .42, phase+62)
    return checked(dict(length=length, colors=list(b["colors"]), tilt=42,
                        tip=2*tip, diameter=2*(r-.5), throat=2*neck,
                        shoulder=shoulder, band=band, crown=crown, eye=0,
                        finial="native", eccentricity=0, motif="tracery", paint={"style": "rings"},
                        loft={"stations": stations, "layers": layers}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--no-ams", action="store_true",
                        help="Use perpendicular colour joints on all four designs for single-filament plates.")
    args = parser.parse_args()
    try:
        replay = prepare(json.loads(args.brief.read_text(encoding="utf-8")))
        designs = [*compose(replay, no_ams=args.no_ams), free_loft(replay)]
        args.output.mkdir(parents=True, exist_ok=True)
        if any(args.output.iterdir()):
            raise ValueError("Use a new or empty output directory")
        for name, value in zip(("replay", "01", "02", "03", "04"), [replay, *designs]):
            with (args.output / (name + ".json")).open("x", encoding="utf-8") as out:
                json.dump(value, out, indent=2, allow_nan=False)
                out.write("\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
