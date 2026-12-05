"""Video de la marioneta pasando por los estados del agente.
Blender -b marioneta.blend --python render_video.py     ->  estados.mp4  (no modifica el .blend)"""
import bpy, math, os
from mathutils import Vector, Quaternion

OUT = os.path.dirname(os.path.abspath(__file__))
sc = bpy.context.scene
arm = bpy.data.objects["Rig"]
mallas = [bpy.data.objects["Marioneta"], bpy.data.objects["Gorro"]]
AX = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))


def pose(hueso, f, x=0.0, y=0.0, z=0.0):
    q = Quaternion(AX[2], math.radians(z)) @ Quaternion(AX[1], math.radians(y)) @ Quaternion(AX[0], math.radians(x))
    rq = arm.data.bones[hueso].matrix_local.to_quaternion()
    pb = arm.pose.bones[hueso]
    pb.rotation_quaternion = rq.inverted() @ q @ rq
    pb.keyframe_insert("rotation_quaternion", frame=f)


def accion(nombre, n, poses):
    """Accion nueva: entra en la pose en 10 fotogramas, la mantiene y vuelve al reposo."""
    act = bpy.data.actions.new(nombre)
    arm.animation_data.action = act
    if hasattr(act, "slots") and arm.animation_data.action_slot is None:
        arm.animation_data.action_slot = act.slots.new(id_type="OBJECT", name="Rig")
    for f, k in ((1, 0), (10, 1), (n - 10, 1), (n, 0)):
        for pb in arm.pose.bones:
            v = poses.get(pb.name, {})
            pose(pb.name, f, **{e: g * k for e, g in v.items()})
    arm.animation_data.action = None
    return act


A = bpy.data.actions
escuchar = accion("escuchando", 60, {"cabeza": {"x": -6, "y": 12}, "muneca": {"x": 5}})
asombro = accion("asombro", 50, {"cabeza": {"x": -8}, "muneca": {"x": -4},
                                 "mandibula_inf": {"x": 21}, "mandibula_sup": {"x": -9}})
# (rotulo, accion, fotogramas, repeticiones, shape keys)
GUION = [("Reposo", A["reposo"], 72, 1, {}),
         ("Escuchando", escuchar, 60, 1, {"sorpresa": .35}),
         ("Pensando", A["pensar"], 80, 1, {}),
         ("Hablando", A["hablar"], 72, 2, {}),
         ("De acuerdo", A["asentir"], 48, 1, {}),
         ("Contento", A["saludo"], 64, 1, {}),
         ("Sorpresa", asombro, 50, 1, {"sorpresa": 1}),
         ("Error", A["negar"], 56, 1, {"apretar": .6})]

for tr in arm.animation_data.nla_tracks:
    tr.mute = True
pista = arm.animation_data.nla_tracks.new(); pista.name = "guion"
mat = bpy.data.materials.new("rotulo")
mat.use_nodes = True
nt = mat.node_tree
em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, 1, 1, 1)
nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])

f0 = 1
for rotulo, act, n, rep, keys in GUION:
    total = n * rep
    st = pista.strips.new(rotulo, f0, act)
    st.action_frame_start, st.action_frame_end = 1, n + (0 if rep > 1 else 0)
    st.repeat = rep
    st.frame_end = f0 + total
    st.extrapolation = "HOLD_FORWARD"
    for ob in mallas:
        for kb in ob.data.shape_keys.key_blocks[1:]:
            v = keys.get(kb.name, 0)
            for f, val in ((f0, 0), (f0 + 8, v), (f0 + total - 8, v), (f0 + total, 0)):
                kb.value = val; kb.keyframe_insert("value", frame=f)
    cu = bpy.data.curves.new(rotulo, "FONT"); cu.body = rotulo; cu.align_x = "CENTER"; cu.size = 0.11
    cu.materials.append(mat)
    t = bpy.data.objects.new("txt_" + rotulo, cu); sc.collection.objects.link(t)
    t.parent = sc.camera; t.location = (0, -0.92, -4)
    for f, oculto in ((f0 - 1, True), (f0, False), (f0 + total, True)):
        t.hide_render = oculto; t.keyframe_insert("hide_render", frame=f)
    f0 += total

sc.frame_start, sc.frame_end = 1, f0 - 1
try:
    sc.render.engine = "BLENDER_EEVEE"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 800, 100
ims = sc.render.image_settings
if hasattr(ims, "media_type"):
    ims.media_type = "VIDEO"
ims.file_format = "FFMPEG"
sc.render.ffmpeg.format = "MPEG4"; sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.constant_rate_factor = "MEDIUM"
sc.render.filepath = os.path.join(OUT, "estados.mp4")
print("FOTOGRAMAS", sc.frame_end)
bpy.ops.render.render(animation=True)
