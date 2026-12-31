"""Two transparent orthographic stills from the same triangles as the viewer.

No browser, Blender, external modules or scratch files. For screen use only.
"""
from functools import lru_cache
from math import ceil, exp, floor, hypot, sqrt
from struct import pack
from zlib import compress, crc32


def _png(w, h, rgba):
    def chunk(tag, data):
        return pack('>I', len(data)) + tag + data + pack('>I', crc32(tag + data))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', compress(rgba, 5)) + chunk(b'IEND', b''))


def _normals(vertices, faces):
    normals = [[0., 0., 0.] for _ in vertices]
    for a, b, c in faces:
        x, y, z = vertices[a]
        i, j, k = vertices[b]
        u, v, w = vertices[c]
        i -= x
        j -= y
        k -= z
        u -= x
        v -= y
        w -= z
        dx, dy, dz = j*w-k*v, k*u-i*w, i*v-j*u
        for n in (normals[a], normals[b], normals[c]):
            n[0] += dx
            n[1] += dy
            n[2] += dz
    for i, (x, y, z) in enumerate(normals):
        gain = 64 / (hypot(x, y, z) or 1.)
        normals[i] = x*gain, y*gain, z*gain
    return normals


def _light(colors):
    bases = [tuple((c/255)**2.2 for c in bytes.fromhex(s[1:])) for s in colors]

    # Cache on a discretised normal sphere. Smooth normals pass across paint
    # boundaries, but every sample takes its colour from its own triangle.
    @lru_cache(maxsize=32768)
    def shade(slot, nx, ny, nz):
        length = hypot(nx, ny, nz) or 1.
        x, y, z = nx/length, ny/length, max(0., nz/length)
        key = max(0., -.39*x + .79*y + .49*z)
        bounce = max(0., .56*x - .81*y + .17*z)
        edge = max(0., .35*x + .65*y - .68*z)
        # Long strips reflected in the surface, parallel to the shaft.
        rx, ry, rz = 2*z*x, 2*z*y, 2*z*z - 1
        side = exp(-.7*(rx+.23)**2 - 8*(ry-.88)**2 - 8*(rz-.4)**2)
        line = exp(-.9*(rx+.22)**2 - 63*(ry-.86)**2 - 63*(rz-.47)**2)
        fill = exp(-.8*(rx-.23)**2 - 14*(ry+.94)**2 - 14*(rz+.24)**2)
        polish = 1.6 if slot else 1
        warm = polish*(.17*side + .25*line + .52*edge*edge)
        cool = .16*fill + .09*(1-z)**3
        diffuse = (.15+1.14*key+.24*bounce+.69*edge+.2*z,
                   .14+1.05*key+.22*bounce+.63*edge+.21*z,
                   .22+.96*key+.42*bounce+.82*edge+.23*z)
        gloss = (warm+.72*cool, .95*warm+.63*cool, .79*warm+cool)
        rgb = [.91*c*d + (.45+.55*sqrt(c))*s
               for c, d, s in zip(bases[slot], diffuse, gloss)]
        peak = max(rgb)
        rolloff = (1-.32*exp(-3.125*(peak-.68)))/peak if peak > .68 else 1
        # Ten bits per channel so four subpixel samples can be added directly.
        r, g, b = (round(255*(v*rolloff)**(1/2.2)) for v in rgb)
        return (1 << 30) + (r << 20) + (g << 10) + b

    return shade


def _project(vertices, normals, p, grip, width):
    # Match the viewer and studio_render.py. X projects to screen right,
    # positive Z to screen up, and depth increases toward the camera.
    a, b = (.19, .10) if grip else (.10, .18)
    u = 1/hypot(1, b)
    v = 1/hypot(1, a*u)

    def camera(x, y, z):
        front = (b*z-y)*u
        return (x+a*u*front)*v, (z+b*y)*u, (front-a*u*x)*v

    pos = [camera(*xyz) for xyz in vertices]
    left = min(x for x, _, _ in pos)
    right = max(x for x, _, _ in pos)
    span = max(p['length']*1.045, (right-left)*1.04)
    if grip:
        span *= .452/1.045
        mid = min(.203*p['length'], left + .45*span)
        aspect = 4.1 if p['finial'] == 'native' else 2.02
    else:
        mid = (left+right)/2
        aspect = 6 if p['finial'] == 'native' else 4.1
    # Preserve scale and centreline, even on tall grafts and offset lofts.
    # Shift within the frame first, then add transparent space if necessary.
    ys = [y for x, y, _ in pos if x < mid+.52*span]
    low, high = min(ys), max(ys)
    scale = width/span
    height = ceil(max(width/aspect, (high-low)*scale*1.08))
    margin = height*.47/scale
    center = max(high-margin, min(0., low+margin))
    projected = [((x-mid)*scale+width/2-.5, (y-center)*scale+height/2-.5, z)
                 for x, y, z in pos]
    return projected, [camera(*n) for n in normals], height + height % 2


def _shot(vertices, normals, faces, paint, p, shade, grip, width):
    # Rasterise at twice the output resolution in each direction.
    w = 2*width
    pos, ns, h = _project(vertices, normals, p, grip, w)
    depth = [-1e9]*(w*h)
    pixels = [0]*(w*h)
    for (i, j, k), slot in zip(faces, paint):
        x, y, z = pos[i]
        x1, y1, z1 = pos[j]
        x2, y2, z2 = pos[k]
        dx, dy = x1-x, y1-y
        du, dv = x2-x, y2-y
        area = dx*dv-du*dy
        if area <= 1e-13 or min(x, x1, x2) >= w:
            continue
        x0 = max(0, ceil(min(x, x1, x2)))
        stop = min(w, floor(max(x, x1, x2))+1)
        if x0 >= stop:
            continue
        nx, ny, nz = ns[i]
        ax, ay, az = ns[j]
        bx, by, bz = ns[k]
        # Barycentric weights in projected space also interpolate depth and
        # vertex normals because the projection is orthographic.
        for row in range(max(0, ceil(min(y, y1, y2))), min(h, floor(max(y, y1, y2))+1)):
            offset = row*w
            da = (row-y)*du
            db = (row-y)*dx
            for col in range(x0, stop):
                sa = (col-x)*dv-da
                if sa < -1e-10:
                    continue
                sb = db-(col-x)*dy
                if sb < -1e-10 or sa+sb > area+1e-10:
                    continue
                a, b = sa/area, sb/area
                c = 1-a-b
                d = c*z+a*z1+b*z2
                ix = offset+col
                if d > depth[ix]:
                    depth[ix] = d
                    pixels[ix] = shade(slot, round(c*nx+a*ax+b*bx),
                                       round(c*ny+a*ay+b*by), round(c*nz+a*az+b*bz))

    # Estimate occlusion by tracing toward the long upper softbox in
    # screen space. Sample at millimetre intervals so both views agree.
    scale = w/(p['length']*(.452 if grip else 1.045))
    steps = []
    for step in range(1, 21):
        t = step*.5
        steps.append((round(t*scale)*w - round(t*scale*.40), 1/t))
    # Resolve coverage without darkening semitransparent edges on light pages.
    stride = 1 + width*4
    rgba = bytearray(stride*(h//2))
    for row in range(h//2):
        j = (h//2-row-1)*stride+1
        start = row*2*w
        for i in range(start, start+w, 2):
            s = pixels[i]+pixels[i+1]+pixels[i+w]+pixels[i+w+1]
            if s:
                n = s >> 30
                occlusion = 0.
                if n == 4 and i-start > 4*scale:
                    base = depth[i] + .14
                    for shift, rate in steps:
                        if i+shift >= len(depth):
                            break
                        slope = (depth[i+shift]-base)*rate
                        if slope > .48:
                            occlusion += min(1., slope-.48)
                gain = (1 - .020*occlusion)/n
                rgba[j] = int(((s >> 20) & 1023)*gain)
                rgba[j+1] = int(((s >> 10) & 1023)*gain)
                rgba[j+2] = int((s & 1023)*gain)
                rgba[j+3] = (255*n+2)//4
            j += 4
    return _png(width, h//2, rgba)


def render(V, F, C, p, *, width=1280):
    """Return transparent full-wand and handle PNG bytes, in that order."""
    if not V or not F or len(C) != len(F) or min(C) < 0 or max(C) >= len(p['colors']):
        raise ValueError('Expected one valid material per face and a nonempty mesh')
    if type(width) != int or not 1 <= width <= 4096:
        raise ValueError('Invalid render width')
    normals = _normals(V, F)
    shade = _light(p['colors'])
    return tuple(_shot(V, normals, F, C, p, shade, grip, width) for grip in (False, True))
