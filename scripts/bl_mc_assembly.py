# -*- coding: utf-8 -*-
"""Blender 5.x: renders the frames of the mobile crane assembly video.

blender -b --factory-startup --python bl_mc_assembly.py -- <test|frames> [first last]
Geometry: obj/assembly_parts.obj, one object per Revit solid (mc_parts_export.py).
Steps, sub-assemblies and timing: assembly/assembly_plan.json (mc_assembly_plan.py).
The crane starts assembled, shatters into its parts, and the parts fly back step by step.
"""
import bpy, os, sys, math, json, random
from mathutils import Vector, Euler

PD = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027\06_product\MobileCrane_Revit_Family"
sys.path.insert(0, os.path.join(PD, "scripts"))
import bl_mc_views as V   # materials, lighting, ground (same look as the documentation renders)

OBJ = os.path.join(PD, "obj", "assembly_parts.obj")
PLAN = os.path.join(PD, "assembly", "assembly_plan.json")
FR = os.path.join(PD, "assembly", "frames")
LOG = os.path.join(PD, "assembly", "bl_assembly.log")
V.LOG = LOG
log = V.log

CEN = Vector((5.2, 0.0, 8.3))      # look-at point: middle of the crane in the reference pose
LENS = 30


def setup_scene():
    sc, cam, ground, mats = V.setup()
    sc.render.fps = 24
    sc.render.film_transparent = False
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=OBJ, forward_axis="Y", up_axis="Z")
    objs = dict((o.name.split(".")[0], o) for o in bpy.data.objects if o not in before)
    for o in objs.values():
        for s in o.material_slots:
            base = s.material.name.split(".")[0] if s.material else ""
            if base in mats:
                s.material = mats[base]
            else:
                log("unmapped material", base)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = next(iter(objs.values()))
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception as e:
        log("smooth", e)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    bpy.ops.object.select_all(action="DESELECT")
    log("parts imported", len(objs))
    return sc, cam, objs


def key(ob, f, loc, rot, interp, easing="AUTO"):
    ob.location = loc
    ob.rotation_euler = rot
    ob.keyframe_insert("location", frame=f)
    ob.keyframe_insert("rotation_euler", frame=f)
    ad = ob.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - f) < 0.01:
                    kp.interpolation = interp
                    kp.easing = easing


def _fcurves(action):
    if hasattr(action, "fcurves") and action.fcurves is not None and len(action.fcurves):
        return action.fcurves
    out = []
    try:   # Blender 5 layered actions
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except Exception:
        pass
    return out


def build_units(sc, objs, plan):
    rnd = random.Random(7)
    tl = plan["timeline"]
    sh0, sh1 = tl["shatter"]
    fl = tl["float_end"]
    nunit = 0
    for s in plan["steps"]:
        for u, ustart in zip(s["units"], s["unit_start"]):
            obs = [objs[n] for n in u]
            mn = Vector((min(o.location.x for o in obs), min(o.location.y for o in obs), min(o.location.z for o in obs)))
            mx = Vector((max(o.location.x for o in obs), max(o.location.y for o in obs), max(o.location.z for o in obs)))
            c = (mn + mx) / 2
            e = bpy.data.objects.new("U%02d_%03d" % (s["step"], nunit), None)
            sc.collection.objects.link(e)
            e.location = c
            e.rotation_mode = "XYZ"
            bpy.context.view_layer.update()
            for o in obs:
                mw = o.matrix_world.copy()
                o.parent = e
                o.matrix_world = mw
            # scatter: outward from the crane centre, upward bias, random spin (a shattered crane)
            d = c - Vector((CEN.x, CEN.y, 3.0))
            d.z = abs(d.z) + 1.5
            d += Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(0, 3)))
            d.normalize()
            far = c + d * rnd.uniform(4.0, 9.5)
            far.z = min(max(far.z, 1.2), 17.0)
            spin = Euler((rnd.uniform(-2.6, 2.6), rnd.uniform(-2.6, 2.6), rnd.uniform(-2.6, 2.6)))
            drift = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1.2)))
            spin2 = Euler((spin.x + rnd.uniform(-0.6, 0.6), spin.y + rnd.uniform(-0.6, 0.6), spin.z + rnd.uniform(-0.6, 0.6)))
            zero = Euler((0, 0, 0))
            hold0 = max(sh0 + 1, ustart)          # parts float until their turn
            arrive = ustart + tl["flight"]
            key(e, sh0, c, zero, "EXPO", "EASE_OUT")
            key(e, sh1, far, spin, "LINEAR")
            key(e, hold0, far + drift * (hold0 - sh1) / 400.0, spin2 if hold0 > sh1 else spin, "CUBIC", "EASE_IN_OUT")
            key(e, arrive, c, zero, "CONSTANT")
            nunit += 1
    log("units", nunit)


def camera(sc, cam, plan):
    tl = plan["timeline"]
    tgt = bpy.data.objects.new("Target", None)
    sc.collection.objects.link(tgt)
    tgt.location = CEN
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    cam.data.lens = LENS
    cam.data.shift_x = 0.06          # crane sits left of centre; the build schedule panel is on the right
    cam.data.shift_y = 0.0          # and a little high, clear of the step caption
    cam.data.clip_end = 2000

    def pos(az, el, r):
        a, b = math.radians(az), math.radians(el)
        return CEN + Vector((r * math.cos(a) * math.cos(b), r * math.sin(a) * math.cos(b), r * math.sin(b)))

    asm0, asm1 = tl["float_end"], tl["assembled"]
    t0, t1 = tl["turn"]
    last = tl["last"]
    pts = []
    for f in range(1, last + 1, 6):
        if f <= tl["shatter"][0]:
            az, el, r = 48 + 4 * f / 36.0, 10, 40
        elif f <= asm0:
            u = (f - tl["shatter"][0]) / float(asm0 - tl["shatter"][0])
            az, el, r = 52 + 4 * u, 10 + 4 * u, 40 + 8 * u
        elif f <= asm1:
            u = (f - asm0) / float(asm1 - asm0)
            az, el, r = 56 + 54 * u, 14 - 4 * u, 48 - 8 * u
        elif f <= t0:
            az, el, r = 110, 10, 40
        elif f <= t1:
            u = (f - t0) / float(t1 - t0)
            az, el, r = 110 + 360 * (0.5 - 0.5 * math.cos(math.pi * u)), 10, 40
        else:
            az, el, r = 470, 10, 40
        cam.location = pos(az, el, r)
        cam.keyframe_insert("location", frame=f)
    for fc in _fcurves(cam.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["test"]
    mode = args[0]
    plan = json.load(open(PLAN))
    sc, cam, objs = setup_scene()
    build_units(sc, objs, plan)
    camera(sc, cam, plan)
    if not os.path.isdir(FR):
        os.makedirs(FR)
    sc.frame_start, sc.frame_end = 1, plan["timeline"]["last"]
    if mode == "test":
        sc.render.resolution_percentage = 50
        sc.eevee.taa_render_samples = 16
        for f in [int(x) for x in args[1:]]:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(PD, "assembly", "test_%04d.png" % f)
            bpy.ops.render.render(write_still=True)
            log("test frame", f)
    else:
        a, b = int(args[1]), int(args[2])
        sc.eevee.taa_render_samples = 32
        for f in range(a, b + 1):
            p = os.path.join(FR, "f_%04d.png" % f)
            if os.path.exists(p):
                continue
            sc.frame_set(f)
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            if f % 25 == 0:
                log("frame", f)
    log("DONE", mode, args[1:])


try:
    main()
except Exception as e:
    import traceback
    log("ERROR", e, traceback.format_exc())
