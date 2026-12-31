"""Animation-only indices for the sweep meshes built by form and carving.

Positions, shading normals, surface colours and the printable solid stay intact.
Unsupported topologies and machines without NumPy use the full draw instead.
"""


def simplify(V, F, C):
    try:
        import numpy as np
    except ImportError:
        return None
    if len(F) < 26000 or len(C) != len(F):
        return None
    # Both generators emit (i, i+1, i+1+stride) for the first strip.
    stride = F[0][2] - 1
    pierced = len(F) == 2 * len(V)
    if (pierced and stride != 144) or stride not in (120, 144) or len(F) != 2 * len(V) - (0 if pierced else 4):
        return None
    if F[-1][2] != len(V) - 1 or F[-2][1] != len(V) - 2:
        return None
    v = np.asarray(V, dtype=np.float64)
    f = np.asarray(F, dtype=np.int32)
    c = np.asarray(C, dtype=np.uint8)
    # The last pair of fans identifies the end of the shaft and of the seal.
    shaft_end = F[-1][0] + 1
    if (len(v) - 2 - shaft_end) % stride:
        return None
    anchors = set()
    if pierced:
        # The two full rings at the lips delimit an interval whose interior
        # rings have two missing arcs. Recover indices without filling the eye.
        entry = np.flatnonzero(v[:shaft_end, 0] == 6.)
        exit_ = np.flatnonzero(v[:shaft_end, 0] == 22.)
        if (len(entry) != stride or len(exit_) != stride or entry[0] % stride or
                (shaft_end - exit_[0]) % stride):
            return None
        cols = np.arange(stride)
        cut = stride // 16
        keep = np.abs((cols + stride//4) % (stride//2) - stride//4) >= cut
        middle = np.arange(entry[-1] + 1, exit_[0], dtype=np.int32)
        if len(middle) % keep.sum():
            return None
        gap = np.full((len(middle)//keep.sum(), stride), -1, np.int32)
        gap[:, keep] = middle.reshape(-1, keep.sum())
        before = np.arange(entry[-1] + 1, dtype=np.int32).reshape(-1, stride)
        after = np.arange(exit_[0], shaft_end, dtype=np.int32).reshape(-1, stride)
        rows = np.concatenate([before, gap, after])
        anchors.update((len(before) - 1, len(before) + len(gap)))
    elif shaft_end % stride:
        return None
    else:
        rows = np.arange(shaft_end, dtype=np.int32).reshape(-1, stride)
    # Lock every colour break. These are material transitions on the actual
    # slanted rings, which cannot be located reliably by a single x plane.
    colours = np.zeros(len(v), dtype=np.uint8)
    np.bitwise_or.at(colours, f, (1 << c[:, None]))
    seam = (colours & (colours - 1)) != 0
    anchors.update(np.flatnonzero(seam[rows].any(axis=1)))
    anchors.update((0, len(rows) - 1))
    # Keep 48 or 60 vertices around each circumference. Rounding about
    # each retained column works symmetrically on both sides of the tunnel.
    step = 3 if stride == 144 else 2
    tolerance = .08 if stride == 144 else .06
    col = ((np.arange(stride) + 1) // step * step) % stride
    ring = v[rows[:, ::step]]
    valid = rows[:, ::step] >= 0
    # Chord-error subdivision in physical units across all angular samples.
    # Allocate more cross-sections to the beads and changing relief than to
    # the nearly straight, smoothly tapered tip.
    chosen = sorted(anchors)
    tasks = list(zip(chosen, chosen[1:]))
    while tasks:
        a, b = tasks.pop()
        if b <= a + 1:
            continue
        t = (np.arange(1, b - a) / (b - a))[:, None, None]
        diff = ring[a+1:b] - (ring[a] + t * (ring[b] - ring[a]))
        err = np.einsum('ijk,ijk->ij', diff, diff)
        err[~valid[a+1:b]] = 0
        i, j = divmod(err.argmax(), err.shape[1])
        if err[i, j] > tolerance**2:
            mid = a + i + 1
            chosen.append(mid)
            tasks.extend(((a, mid), (mid, b)))
    # Remap indices and discard only the collapsed triangles. Each retained
    # triangle automatically inherits the correct winding and source colour.
    mapping = np.arange(len(v), dtype=np.int32)
    chosen = np.sort(chosen)
    nearest = np.searchsorted((chosen[:-1]+chosen[1:])*.5, np.arange(len(rows)))
    dest = rows[chosen[nearest]][:, col]
    use = rows >= 0
    if np.any(dest[use] < 0):
        return None
    mapping[rows[use]] = dest[use]
    seal = np.arange(shaft_end, len(v) - 2).reshape(-1, stride)
    mapping[seal] = seal[(np.arange(len(seal)) // 2) * 2][:, col]
    triangles = mapping[f]
    i,j,k = triangles.T
    live = (i != j) & (i != k) & (j != k)
    faces = triangles[live]
    retained = np.unique(faces)
    masks = np.zeros_like(colours)
    np.bitwise_or.at(masks, faces, 1 << c[live, None])
    if (len(faces) >= len(f) or set(c[live]) != set(c) or
            not np.array_equal(masks[retained], colours[retained]) or
            2 * len(retained) - len(faces) != (0 if pierced else 4)):
        return None
    return faces.ravel().tolist(), c[live].tolist()
