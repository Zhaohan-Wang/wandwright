"""Bind transparent artwork to its source mesh and material order."""
from hashlib import sha256
from pathlib import Path
from struct import Struct

def manifest(folder, vertices, faces, paint, palette):
    # Compare the same precision as the gallery's GPU vertex stream.
    mesh = sha256()
    vector, triangle = Struct('<3f'), Struct('<3I')
    for v in vertices:
        mesh.update(vector.pack(*v))
    for f in faces:
        mesh.update(triangle.pack(*f))
    mesh.update(bytes(paint))
    files = {}
    for name in ('wand.png', 'grip.png'):
        png = (Path(folder) / name).read_bytes()
        if png[:8] != b'\x89PNG\r\n\x1a\n' or png[25] != 6:
            raise ValueError('Expected an RGBA render: ' + name)
        files[name] = sha256(png).hexdigest()
    return dict(mesh=mesh.hexdigest(), palette=palette, files=files)
