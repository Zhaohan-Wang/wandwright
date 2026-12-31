"""Parametric organic loft study. Each half of a study can be used independently."""
import math
import sys

sys.dont_write_bytecode = True
from form import checked

# Name, length in quarter inches, shoulder fraction, two PLA colours, then
# ten palm radii (half widths), aspect, power, roll, dorsal sweep, relief.
# The remaining fields specify tip radius, two offsets, frequency, axial growth.
STUDIES = {
 21: ("曲竹", 49,.326,"213C31 C0AC63",[8,7,7,9,7,6.8,8.6,6.4,6.1,8],.97,2.2,11,1,"ribs",2.55,3,7,.75,"nodes"),
 22: ("长骨", 51,.357,"C3AD87 513D30",[12,12.8,8,6,5.9,5.7,6.2,7,10,10.8],.71,2.6,-68,-3,"pits",3,2,-9,.54,"bone"),
 23: ("瘤木", 44,.382,"573329 C39256",[11,7.8,11,7,9.7,8,6,9,7.7,6.5],.88,1.9,48,4.5,"bark",2.8,-8,6,1.83,"knots"),
 24: ("月荚", 41,.363,"513545 D3B384",[6,7.6,9,11,12,12.4,11,8,6,5],.65,2.05,29,-4,"cord",2.45,8,9,.39,"pod"),
 25: ("铃兰茎", 47,.374,"3B5E51 E4D7B5",[10,8.5,6.7,6,6.4,7,8.3,10,12,6.4],.91,2,-92,2.8,"petals",2.55,6,-6,1.22,"bud"),
 26: ("鳞尾", 45,.338,"253745 93B8A9",[7.2,9.1,11.2,10.5,9.4,8.4,7.6,6.6,6,5.7],.79,2.5,111,-2,"scales",2.6,8,4,1.51,"tail"),
 27: ("棱角长锥", 50,.314,"342532 AC7256",[13,12.6,12.1,11,10,9.4,8.3,7.6,7,6.7],.63,1.52,145,1,"ribs",3.1,0,0,0,"cone"),
 28: ("游蛇", 46,.335,"1A3537 B49F63",[11,11.8,9.2,6.4,6.6,7.4,6.8,7.7,7.3,6.3],.72,2.13,38,5,"scales",2.64,10,8,2.16,"coil"),
 29: ("双翅果", 43,.379,"7A412C D9AC75",[13.4,10.7,6.4,6,8,10,13.1,10.3,6.8,5.8],.57,2.3,172,-2.3,"cord",2.55,9,-3,.78,"wing"),
 30: ("深海螺", 48,.344,"24304B C18164",[7.6,10.8,12.2,9.4,6.8,9.2,8,6.2,8.3,6.4],.86,2.05,-122,3.1,"braid",2.92,-6,8,1.37,"helix"),
 31: ("鹿角尖", 42,.384,"594735 C8B28B",[8.2,8,9,7.2,6.8,9.7,6.8,6,8.8,7.4],.85,1.83,86,-5,"bark",2.8,9,-10,.68,"antler"),
 32: ("柳叶", 51,.31,"2A4142 A4B493",[6,8,10.7,12.6,12,9.6,8,7,6.4,5.9],.56,1.74,52,3.8,"cord",2.48,5,9,.48,"blade"),
 33: ("珊瑚枝", 40,.39,"8B4233 E0B188",[11.8,7,8.2,6.8,10.4,9.5,7.2,6.9,9.6,8.1],.93,2.21,-47,4.1,"pits",3.18,6,9,1.59,"reef"),
 34: ("燕羽", 46,.365,"272339 ADA5C4",[6.3,7,7.4,7,9,11.6,12.1,11.5,9,6],.59,1.63,-34,-3.4,"runes",2.61,-9,-4,.97,"quill"),
 35: ("龙舌兰", 48,.318,"355449 B89354",[8.2,12.8,11.4,7.5,6,6.3,7.8,11,9.6,6],.77,2.77,130,2.4,"petals",2.76,-7,-8,.63,"spine"),
 36: ("枯藤", 50,.362,"40261F 937653",[10.8,8.2,6.9,7.9,6.2,7.4,6.8,7.6,6.3,5.9],.93,2.12,-157,-4.5,"braid",2.54,8,-8,2.53,"vine"),
 37: ("鲸肋", 44,.374,"2D424C C8B69B",[12.7,11.2,9.6,8.3,6.3,6.7,7,7.8,8.4,9.6],.69,3.02,-23,5.5,"ribs",3.12,-4,11,.28,"rib"),
 38: ("灯笼果", 43,.359,"593033 D8985A",[9.5,12.8,13,9.2,6.5,6.4,6.6,7.1,7.6,6.1],.94,2.16,20,-1.4,"ribs",2.48,1,-6,1.31,"fruit"),
 39: ("荆棘鞭", 51,.347,"452533 96705A",[6.8,9.6,7.8,10.2,7.9,6.6,8.8,6.6,7.4,5.6],.81,1.95,91,-3.8,"bark",2.53,-9,5,1.06,"thorn"),
 40: ("鸢尾花苞", 47,.385,"363151 B4A3CD",[11.6,8.8,7.3,6.5,6.8,7.1,7.9,9.8,12.3,11],.78,2.27,-166,4.2,"petals",2.75,5,5,1.72,"iris")
}


def design(number, *, shaft=None, length=None, colors=None):
    """Combine one palm and another taper. Length is in millimetres."""
    name,q,shoulder,palette,widths,aspect,power,roll,sweep,kind,*_ = STUDIES[number]
    tip,dy,dz,freq,mode = STUDIES[number if shaft is None else shaft][-5:]
    L = round(q*6.35,2) if length is None else length
    crown = 23 if L<265 else 25
    shoulder=max(shoulder,(39+41+crown/2)/L)
    d = shoulder*L
    rows = []

    def add(x,y,z,m=2,r=0,b=0,c=0):
        rows.append([round(x/L,7),*(round(v,4) for v in (y,z,m,r,b,c))])

    sin,cos,pi=math.sin,math.cos,math.pi
    add(0,7.3,9)
    add(3,8.6,10)
    for t,y in zip((.075,.137,.21,.291,.396,.53,.66,.78,.9,1), widths):
        f=sin(pi*t)
        add(t*d,y,max(5.35,y*aspect+.66*cos(4*pi*t)),power,roll*t,
            sweep*sin(2*pi*t)*f,sweep*f)
    # Nodes use independently positioned growth centres, with one-sided
    # spurs or flattened blades rather than repeated rings around the shaft.
    growth={
        "nodes":[.11,.33,.58,.8],"bone":[.12,.86],"knots":[.07,.23,.46,.54,.76],
        "pod":[.16],"bud":[.1,.47],"tail":[.09,.21,.33],"cone":[],
        "coil":[.14,.66],"wing":[.34,.76],"helix":[.06,.18,.32,.49,.68],
        "antler":[.15,.39,.74],"blade":[.51],"reef":[.16,.27,.52,.81],
        "quill":[.14],"spine":[.1,.19,.28,.37],"vine":[.21,.49,.7],
        "rib":[.28],"fruit":[.12,.63],"thorn":[.1,.27,.51,.69,.82],"iris":[.06,.21]
    }[mode]
    wing=mode in ("blade","wing","quill","rib")
    for j in range(1,33):
        u=j/32
        env=sin(pi*u)
        phi=2*pi*freq*u
        w=.117 if wing else .043 if mode in ("fruit","pod","bud","bone") else .018
        knot=sum(math.exp(-((u-g)/w)**2)*(1-.65*g) for g in growth)
        base=tip+(5.75-tip)*(1-u)**(1.15 if mode!="cone" else .74)
        rise=(3.12 if wing else 1.85)*knot
        y=base+rise
        z=base+rise*(.16 if wing else .77)
        ex=1+(power-1)*.75+.25
        offset=rise*1.55 if mode in ("thorn","antler","reef") else 0
        add(d+(L-d)*u,y,z,2+(ex-2)*env,roll*(1+u),
            dy*env*sin(phi)+offset,dz*env*cos(phi))
    n=3+number%5
    layers=[[.018,round(shoulder+.035,4),kind,n,round(roll/310,3),.94,number*8],
            [.024,round(shoulder*.84,4),"cord",2,round(roll/248,3),-.49,18],
            [round(shoulder*.76,4),round(shoulder+.103,4),"petals" if number%2 else "ribs",n+1,.17,.64,8],
            [round(shoulder+.053,4),.794,"cord" if wing else kind,2+number%3,
             round(.21+freq*.31,3),.48,26]]
    return checked(dict(length=L, shoulder=shoulder, band=39, crown=crown, tilt=42,
                        tip=tip*2, eye=0, eccentricity=0, finial="native",
                        loft={"stations":rows,"layers":layers},
                        colors=colors or ["#"+s for s in palette.split()],
                        paint={"style":"structure",
                               "features":["layer:0","layer:2" if number%2 else "layer:1"],
                               "width":.61 if kind in ("pits","scales","runes") else .48}))


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int, choices=STUDIES, help="Base grip study")
    parser.add_argument("output", type=Path, help="New design JSON")
    parser.add_argument("--shaft", type=int, choices=STUDIES, help="Override taper and growth")
    parser.add_argument("--length", type=float, help="Length in mm, 250 to 330")
    parser.add_argument("--colors", nargs=2, metavar=("WOOD", "ACCENT"),
                        help="Two #RRGGBB filament colours in shell quotes")
    args = parser.parse_args()
    try:
        if args.length is not None and not 250 <= args.length <= 330:
            raise ValueError("Length must be between 250 and 330 mm")
        spec = design(args.number, shaft=args.shaft, length=args.length, colors=args.colors)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(spec, out, indent=2, allow_nan=False)
            out.write("\n")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
