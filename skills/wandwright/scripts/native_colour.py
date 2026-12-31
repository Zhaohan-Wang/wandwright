"""Material selectors evaluated on the native carving's signed displacement.

The caller supplies the exact relief value it adds to each station's radius,
before translating the centreline or bending the shaft. The moulding boundaries
B, A and H are the same three construction planes used by carving.carve.
"""

FEATURES = ("ridge", "groove", "crown", "collar", "boss", "shaft", "graft")


def score(p, features, s, delta, B, A, H):
    """Return two local feature strengths, in the order of the requested tags.

    A raised rib and the neighbouring recess have opposite displacement signs.
    Leave neutral stock uncoloured, even when a relief is interrupted by a rest.
    Grafts are assigned on their own triangles by finial.sculpt.
    """
    if s >= H:
        region = "shaft"
    elif s >= A:
        region = "crown"
    elif s >= B:
        region = "groove" if delta < 0 else "ridge"
    else:
        region = "boss"

    # The rod and the small pommel reliefs are shallower than the grip.
    # Use relative depth so changing relief strength preserves fine details.
    height = -delta if region == "groove" else delta
    if region == "boss":
        scale = .71
    elif region == "shaft":
        scale = .68 * p["relief"]
    elif region == "groove":
        scale = .80 * p["relief"]
    else:
        scale = p["relief"]
    strength = min(1., height / scale) if height > 0. else 0.
    # 'collar' takes the complete shoulder piece, including recessed faces.
    full = 1. if region == "crown" else 0.
    a = features[0]
    b = features[1] if len(features) > 1 else None
    return (strength if a == region else full if a == "collar" else 0.,
            strength if b == region else full if b == "collar" else 0.)
