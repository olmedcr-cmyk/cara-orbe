"""Renderiza poses de comprobacion.  Blender -b marioneta.blend --python render_previas.py -- [pose ...]"""
import bpy, os, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "previas")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
arm = bpy.data.objects["Rig"]
# nombre: (clip, fotograma, shape keys)
POSES = {"reposo": ("reposo", 1, {}), "boca": ("boca", 25, {}), "pensar": ("pensar", 30, {}),
         "saludo": ("saludo", 9, {}), "hablar": ("hablar", 17, {}),
         "sorpresa": ("boca", 14, {"sorpresa": 1}), "apretar": ("reposo", 1, {"apretar": 1}),
         "negar": ("negar", 8, {}), "asentir": ("asentir", 8, {})}
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
escala = 100
if args and args[0].isdigit():
    escala = int(args.pop(0))
sc.render.resolution_percentage = escala
for nombre in (args or POSES):
    clip, f, keys = POSES[nombre]
    for tr in arm.animation_data.nla_tracks:
        tr.mute = tr.name != clip
    for ob in (bpy.data.objects["Marioneta"], bpy.data.objects["Gorro"]):
        for kb in ob.data.shape_keys.key_blocks[1:]:
            kb.value = keys.get(kb.name, 0)
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, nombre + ".png")
    bpy.ops.render.render(write_still=True)
