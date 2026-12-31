"""Independent Blender check of the serialized 3MF surface. Use on local forge outputs."""
import bpy,sys,zipfile,re,json
from mathutils.bvhtree import BVHTree
from collections import Counter
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
with zipfile.ZipFile(args[0]) as z:
    if z.getinfo('3D/3dmodel.model').file_size>125000000:
        raise ValueError('Unexpectedly large project')
    s=z.read('3D/3dmodel.model').decode()
points=[tuple(map(float,t)) for t in re.findall(r'<vertex x="(.*?)" y="(.*?)" z="(.*?)"/>',s)]
faces=[tuple(map(int,t)) for t in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',s)]
if not points or not faces:raise ValueError('Expected local forge output')
mesh=bpy.data.meshes.new('Validation')
mesh.from_pydata(points,[],faces);mesh.update()
if mesh.validate(verbose=True):raise ValueError('Mesh would require repairs')
tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
hits=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(faces[i])&set(faces[j])]
stat={'vertices':len(points),'triangles':len(faces),'non_adjacent_intersections':len(hits)}
print(json.dumps(stat))
if hits:raise ValueError('Non-adjacent intersections '+str(hits[:6]))
