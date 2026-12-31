"""Generate compact meshes for the offline studio with NumPy and Manifold3D.

From the repository root, install dependencies with
    python -m pip install -r requirements.txt
Then run
    python tools/studio/mesh.py --work build/studio
    python tools/studio/mesh.py --work build/studio --only 41

Each low/NN.bin uses untransformed model coordinates in millimetres. The
little-endian layout is uint32 vertex and triangle counts, float32 XYZ
triples, uint16 triangle index triples and a uint8 feature bit mask per face.
These reduced meshes are for interactive previews only.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct
import sys
from tempfile import NamedTemporaryFile

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parents[2] / "skills" / "wandwright"
COLLECTION = SKILL / "references" / "collection"
sys.path.insert(0, str(SKILL / "scripts"))


def simplify(model, finial):
    """Aim for 27,600 faces while retaining curved forms and colour borders."""
    import manifold3d as mf

    # Start with a higher tolerance for the denser grafts. The swan neck
    # has particularly close stations around its head and bill.
    tolerance = {"native": 0.12, "swan": 0.27}.get(finial, 0.164)
    lower, upper = 0.015, 0.48
    source = model
    for _ in range(9):
        result = source.simplify(tolerance)
        if result.status() != mf.Error.NoError:
            raise ValueError(f"Simplification failed: {result.status()}")
        count = result.num_tri()
        if 20_200 <= count <= 34_500:
            return result
        if count > 34_500:
            lower, source = tolerance, result
        else:
            # A coarser mesh cannot restore detail. Retry from the original.
            upper, source = tolerance, model
        estimate = tolerance * (count / 27_600) ** 0.81
        tolerance = estimate if lower < estimate < upper else (lower * upper) ** 0.5
    raise ValueError(f"Could not meet the preview budget, last face count {count}")


def encode(spec):
    import manifold3d as mf
    import numpy as np
    from form import surface

    vertices, faces, colours = surface(spec, parts=True)
    if spec['paint']['style']=='structure':
        for i,feature in enumerate(spec['paint']['features']):
            size=sum(1 for x in colours if x & (1<<i))
            if size<100:
                raise ValueError(f"Missing or too small {feature} on {spec['paint']} ({size} faces)")
    # Assign a shared ID to each material. Manifold preserves these regions
    # across collapses and returns the ID for each new triangle.
    mesh = mf.Mesh64(
        np.asarray(vertices, dtype=np.float64),
        np.asarray(faces, dtype=np.uint64),
        face_id=np.asarray(colours, dtype=np.uint64),
    )
    palette = set(colours)
    del vertices, faces, colours
    source = mf.Manifold(mesh)
    if source.status() != mf.Error.NoError:
        raise ValueError(f"Invalid source mesh: {source.status()}")
    preview = simplify(source, spec.get("finial", "native"))
    if preview.genus() != source.genus():
        raise ValueError("Simplification changed the topology")
    output = preview.to_mesh64()
    xyz = np.asarray(output.vert_properties, dtype="<f4")
    indices = np.asarray(output.tri_verts)
    ids = np.asarray(output.face_id)
    n, m = len(xyz), len(indices)
    if not (0 < n < 60_000 and xyz.shape == (n, 3) and np.isfinite(xyz).all()):
        raise ValueError("Invalid preview vertices")
    if indices.shape != (m, 3) or indices.max() >= n:
        raise ValueError("Invalid triangle indices")
    if ids.shape != (m,) or set(ids) != palette or max(palette) > 255:
        raise ValueError("Palette mismatch after simplification")
    a, b, c = xyz[indices].transpose(1, 0, 2)
    if not np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0):
        raise ValueError("A triangle collapsed during float32 conversion")
    return b"".join((
        struct.pack("<II", n, m),
        xyz.tobytes(),
        indices.astype("<u2").tobytes(),
        ids.astype("u1").tobytes(),
    ))


def build(source, out):
    path = out / (source.stem + ".bin")
    data = encode(json.loads(source.read_text(encoding="utf-8")))
    # Publish only complete buffers, even if a rebuild is interrupted.
    with NamedTemporaryFile(dir=out, delete=False) as handle:
        handle.write(data)
    Path(handle.name).replace(path)
    n, m = struct.unpack_from("<II", data)
    print(f"{path}  {n} vertices  {m} triangles  {len(data)} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Rebuild offline studio meshes.")
    parser.add_argument("--work", required=True, type=Path, help="Parent of the low/ output folder")
    parser.add_argument("--only", type=int, metavar="NN", help="Build a single collection entry")
    args = parser.parse_args()
    if args.only is None:
        sources = sorted(COLLECTION.glob("[0-9][0-9].json"))
    else:
        sources = [COLLECTION / f"{args.only:02d}.json"]
    if not sources or not all(path.is_file() for path in sources):
        parser.error(f"No matching collection entry in {COLLECTION}")
    out = args.work.expanduser().resolve() / "low"
    out.mkdir(parents=True, exist_ok=True)
    if len(sources) == 1:
        build(sources[0], out)
    else:
        with ProcessPoolExecutor(max_workers=2) as pool:
            list(pool.map(build, sources, [out] * len(sources)))


if __name__ == "__main__":
    main()
