"""Blender background render of the exact parametric mesh. No network or add-ons."""
import sys,json,math,os
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from form import surface,checked
from render_match import manifest
args=sys.argv[sys.argv.index('--')+1:]
p=checked(json.loads(Path(args[0]).read_text(encoding='utf-8')))
folder=Path(args[1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
quality=int(args[2]) if len(args)>2 else 1600
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12 if quality>1350 else 5
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.use_adaptive_sampling=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.19,.235,.29,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=-.63

def color(c):
    return tuple((x/255.)**2.2 for x in bytes.fromhex(c[1:]))+(1.,)
def finish(c,k):
    mat=bpy.data.materials.new('PLA '+c)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    bs=nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=color(c)
    # Pale ivory and jade colours need broader, non-metallic highlights.
    pale=min(bytes.fromhex(c[1:]))>=165
    bs.inputs['Roughness'].default_value=.38 if pale else (.445 if not k else .388)
    bs.inputs['Metallic'].default_value=.03 if pale else (.09 if not k else .44)
    grain=nodes.new('ShaderNodeTexNoise')
    tc=nodes.new('ShaderNodeTexCoord')
    grain.inputs['Scale'].default_value=285
    grain.inputs['Detail'].default_value=2
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.095
    bump.inputs['Distance'].default_value=.00085
    link=mat.node_tree.links.new
    link(tc.outputs['Object'],grain.inputs['Vector'])
    link(grain.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs['Normal'],bs.inputs['Normal'])
    return mat
V,F,C=surface(p)
if any(min(bytes.fromhex(c[1:]))>=165 for c in p['colors']):
    # Roll off bright highlights without flattening a contrasting dark shaft.
    try:
        scene.view_settings.view_transform='Khronos PBR Neutral'
    except TypeError:
        scene.view_settings.exposure-=.38
mesh=bpy.data.meshes.new('Watertight surface')
mesh.from_pydata([(x*.01,y*.01,z*.01) for x,y,z in V],[],F)
mesh.update()
wand=bpy.data.objects.new('Wand',mesh)
scene.collection.objects.link(wand)
for i,c in enumerate(p['colors']):mesh.materials.append(finish(c,i))
mesh.polygons.foreach_set('material_index',C)
mesh.polygons.foreach_set('use_smooth',[True]*len(F))
mesh.update()
L=p['length']*.01
def light(name,pos,target,size,height,power,tint):
    d=bpy.data.lights.new(name,'AREA')
    d.energy=power; d.shape='RECTANGLE'; d.size=size; d.size_y=height;d.color=tint
    obj=bpy.data.objects.new(name,d);scene.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
target=(L*.41,0,0)
light('Softbox',(.60,-.76,1.15),target,3,.58,40,(1,.935,.84))
light('Skylight',(.98,.75,.75),target,3.3,.29,52,(.75,.88,1))
light('Fill',(.44,-.48,-.78),target,2.6,.35,11,(.53,.73,1.))
light('Warm edge',(2.,.68,-.46),target,2.6,.24,39,(1.,.68,.38))
light('Pommel',(-.64,-.43,.11),(.08,0,0),.68,.75,9,(.82,.92,1.))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type='ORTHO'
def shot(name,focus,view,span,aspect,rotation=0):
    focus=Vector((focus,0.,0.))
    up=Vector((1,0,0))
    v=Vector(view).normalized()
    cam.location=focus+v*6
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=(-v).to_track_quat('-Z','Y')
    d=cam.rotation_quaternion.inverted()@up
    roll=math.atan2(d.y,d.x)-math.radians(rotation)
    cam.rotation_quaternion=cam.rotation_quaternion@Quaternion((0,0,1),roll)
    cam.data.ortho_scale=span
    scene.render.resolution_x=quality
    scene.render.resolution_y=round(quality/aspect)
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
shot('wand',L*.5,(-.10,-1,.18),L*1.045,4.1 if p['finial']!='native' else 6.0,0)
shot('grip',L*.203,(-.19,-1,.10),L*.452,2.02 if p['finial']!='native' else 4.1,0)
(folder/'render.json').write_text(json.dumps(manifest(folder,V,F,C,p['colors']),indent=2))
quality=min(quality,800)
shot('seal',.018,(-1.0,-.42,.29),.26,1.,0) if 'seal' in args else None
