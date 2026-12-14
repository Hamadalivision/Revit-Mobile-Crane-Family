# -*- coding: utf-8 -*-
"""Blender 5.x: renders the mobile crane documentation views from the OBJ states exported by Revit.

blender -b --factory-startup --python bl_mc_views.py -- [all|test]
Writes <PD>/renders/*.png. Geometry is exactly the Revit family geometry (exported per state by mc_product.py).
"""
import bpy, os, sys, math
from mathutils import Vector

PD = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027\06_product\MobileCrane_Revit_Family"
OBJ = os.path.join(PD, "obj")
OUT = os.path.join(PD, "renders")
LOG = os.path.join(PD, "bl_views.log")


def log(*a):
    with open(LOG, "a") as fh:
        fh.write(" ".join(str(x) for x in a) + "\n")


def srgb(c):
    return tuple(((x / 255.0 + 0.055) / 1.055) ** 2.4 if x / 255.0 > 0.04045 else x / 255.0 / 12.92 for x in c)


MATS = {  # colour, metallic, roughness, alpha, emission
    "EZMC_Yellow_Paint": ((246, 184, 0), 0.15, 0.32, 1.0, 0),
    "EZMC_Chassis_DarkGrey": ((52, 55, 60), 0.35, 0.5, 1.0, 0),
    "EZMC_Tyre_Black": ((18, 18, 19), 0.0, 0.85, 1.0, 0),
    "EZMC_Rim_Grey": ((92, 96, 102), 0.6, 0.4, 1.0, 0),
    "EZMC_Warning_White": ((238, 238, 232), 0.0, 0.4, 1.0, 0),
    "EZMC_Telescope_Grey": ((150, 155, 162), 0.3, 0.4, 1.0, 0),
    "EZMC_Cylinder_Chrome": ((225, 228, 232), 1.0, 0.08, 1.0, 0),
    "EZMC_Steel_Cable": ((90, 92, 96), 0.9, 0.4, 1.0, 0),
    "EZMC_Stabilizer": ((200, 38, 32), 0.2, 0.4, 1.0, 0),
    "EZMC_Glass": ((70, 100, 125), 0.0, 0.04, 0.45, 0),
    "EZMC_Ladder_Handrail": ((150, 152, 156), 0.8, 0.35, 1.0, 0),
    "EZMC_Hook": ((205, 30, 28), 0.2, 0.35, 1.0, 0),
    "EZMC_Counterweight_Grey": ((78, 80, 85), 0.3, 0.6, 1.0, 0),
    "EZMC_Light_White": ((250, 250, 240), 0.0, 0.2, 1.0, 2.0),
    "EZMC_Light_Amber": ((255, 150, 0), 0.0, 0.2, 1.0, 2.0),
    "EZMC_Light_Red": ((220, 20, 20), 0.0, 0.2, 1.0, 1.5),
}


def make_mat(name, spec):
    col, met, rough, alpha, em = spec
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = srgb(col) + (1.0,)
    b.inputs["Metallic"].default_value = met
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if em:
        try:
            b.inputs["Emission Color"].default_value = srgb(col) + (1.0,)
            b.inputs["Emission Strength"].default_value = em
        except Exception:
            pass
    if alpha < 1:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    return m


def setup():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.eevee.taa_render_samples = 64
        sc.eevee.use_raytracing = True
        sc.eevee.use_shadows = True
    except Exception as e:
        log("eevee opts", e)
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    except Exception as e:
        log("view", e)
    w = bpy.data.worlds.new("Sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    try:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "MULTIPLE_SCATTERING"
        sky.sun_elevation = math.radians(40)
        sky.sun_rotation = math.radians(-40 + 90)
        try:
            sky.sun_disc = False
        except Exception:
            pass
        nt.links.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.22
    except Exception as e:
        log("sky", e)
        bg.inputs[0].default_value = srgb((170, 200, 230)) + (1,)
    sd = bpy.data.lights.new("Sun", "SUN")
    sd.energy = 3.2
    sd.angle = math.radians(2.0)
    sun = bpy.data.objects.new("Sun", sd)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(45), 0, math.radians(-40))
    # fill light from the opposite side so the shaded faces keep detail
    fd = bpy.data.lights.new("Fill", "SUN")
    fd.energy = 0.8
    fill = bpy.data.objects.new("Fill", fd)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(60), 0, math.radians(140))
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -0.005))
    g = bpy.context.active_object
    g.name = "Ground"
    gm = bpy.data.materials.new("Ground")
    gm.use_nodes = True
    gb = gm.node_tree.nodes.get("Principled BSDF")
    gb.inputs["Base Color"].default_value = srgb((190, 188, 180)) + (1,)
    gb.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(gm)
    cd = bpy.data.cameras.new("Cam")
    cd.clip_end = 5000
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    mats = dict((n, make_mat(n, s)) for n, s in MATS.items())
    st = bpy.data.worlds.new("Studio")
    st.use_nodes = True
    st.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 1.0, 1.0, 1)
    st.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    STUDIO.update(sky=w, studio=st, ground=gm)
    return sc, cam, g, mats


STUDIO = {}


STATES = {}


def load_state(name, mats):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=os.path.join(OBJ, name + ".obj"), forward_axis="Y", up_axis="Z")
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        for s in o.material_slots:
            base = s.material.name.split(".")[0] if s.material else ""
            if base in mats:
                s.material = mats[base]
            else:
                log("unmapped material", base)
        try:
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
            o.select_set(False)
        except Exception as e:
            pass
    STATES[name] = objs
    return objs


def show(name):
    for n, objs in STATES.items():
        for o in objs:
            v = n != name
            o.hide_render = v
            o.hide_viewport = v


def bbox(name):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in STATES[name]:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn[i], w[i]) for i in range(3)))
            mx = Vector((max(mx[i], w[i]) for i in range(3)))
    return mn, mx


def aim(cam, loc, tgt, up=None):
    cam.location = Vector(loc)
    d = Vector(tgt) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", up or "Y").to_euler()


def ortho(sc, cam, name, direction):
    """direction: unit vector from the target towards the camera."""
    mn, mx = bbox(name)
    c = (mn + mx) / 2
    size = mx - mn
    dvec = Vector(direction).normalized()
    # extents seen in the image plane
    if abs(dvec.z) > 0.9:
        w, h = size.x, size.y
    elif abs(dvec.x) > 0.9:
        w, h = size.y, size.z
    else:
        w, h = size.x, size.z
    aspect = sc.render.resolution_x / float(sc.render.resolution_y)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(w, h * aspect) * 1.12
    dist = 300
    loc = c + dvec * dist
    if abs(dvec.z) > 0.9:
        cam.location = loc
        # top: x to the right, y up the image; bottom: mirrored so the front still points right
        cam.rotation_euler = (0, 0, 0) if dvec.z > 0 else (math.pi, 0, 0)
    else:
        aim(cam, loc, c, "Y")


def persp(sc, cam, name, az, el, lens=35, pad=1.06, tgt=None):
    """Perspective camera on direction (az, el) that fits the state's bounding box corners in the frame."""
    mn, mx = bbox(name)
    c = (mn + mx) / 2 if tgt is None else Vector(tgt)
    cam.data.type = "PERSP"
    cam.data.lens = lens
    th = math.tan(math.atan(36.0 / 2 / lens))
    tv = th * sc.render.resolution_y / sc.render.resolution_x
    a, e = math.radians(az), math.radians(el)
    back = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    fwd = -back
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    if tgt is None:
        corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    else:
        corners = [c + Vector((dx, dy, dz)) for dx in (-pad * 4, pad * 4) for dy in (-pad * 3, pad * 3) for dz in (-pad * 2, pad * 2)]
    dist = 1.0
    for p in corners:
        v = p - c
        x, y, z = v.dot(right), v.dot(up), v.dot(fwd)
        dist = max(dist, z + abs(x) * pad / th, z + abs(y) * pad / tv)
    aim(cam, c + back * dist, c)


def shot(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log("rendered", os.path.basename(path))


VIEWS = [  # file, state, kind, args
    ("view_01_front.png", "default", "ortho", (1, 0, 0)),
    ("view_02_rear.png", "default", "ortho", (-1, 0, 0)),
    ("view_03_left.png", "default", "ortho", (0, 1, 0)),
    ("view_04_right.png", "default", "ortho", (0, -1, 0)),
    ("view_05_top.png", "default", "ortho", (0, 0, 1)),
    ("view_06_bottom.png", "default", "ortho", (0, 0, -1)),
    ("view_07_isometric.png", "default", "persp", dict(az=-45, el=30, lens=35)),
    ("config_01_retracted_transport.png", "retracted", "persp", dict(az=-40, el=22, lens=40)),
    ("config_02_boom_extended.png", "extended", "persp", dict(az=-60, el=20, lens=35)),
    ("config_03_boom_elevated.png", "elevated", "persp", dict(az=-55, el=18, lens=35)),
    ("config_04_outriggers_deployed.png", "outriggers_deployed", "persp", dict(az=-35, el=35, lens=40)),
    ("config_05_outriggers_stowed.png", "outriggers_stowed", "persp", dict(az=-35, el=35, lens=40)),
    ("config_06_slewed_side.png", "slewed_side", "persp", dict(az=-30, el=25, lens=35)),
    ("hero_01_three_quarter.png", "default", "persp", dict(az=-38, el=12, lens=30)),
    ("hero_02_cab_detail.png", "retracted", "persp", dict(az=-25, el=14, lens=50, pad=1.0, tgt=(6.0, 0, 2.2))),
    ("hero_03_rear_quarter.png", "default", "persp", dict(az=-150, el=15, lens=30)),
    ("compare_reference.png", "reference_pose", "persp_white", dict(az=75, el=12, lens=45, pad=0.97)),
    ("compare_cab_detail.png", "reference_pose", "persp_white", dict(az=55, el=14, lens=40, pad=1.6, tgt=(4.0, 0, 2.3))),
]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["test"]
    which = args[0]
    sc, cam, ground, mats = setup()
    views = VIEWS if which == "all" else [v for v in VIEWS if v[0].startswith("compare")]
    for st in sorted(set(v[1] for v in views)):
        load_state(st, mats)
    log("loaded", len(STATES))
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    for fn, st, kind, a in views:
        show(st)
        ground.hide_render = (kind == "ortho" and a[2] < 0) or kind == "persp_white"
        sc.render.film_transparent = kind == "persp_white"
        white = kind == "persp_white"
        sc.world = STUDIO["studio"] if white else STUDIO["sky"]
        gb = STUDIO["ground"].node_tree.nodes.get("Principled BSDF")
        gb.inputs["Base Color"].default_value = (0.92, 0.92, 0.92, 1) if white else srgb((190, 188, 180)) + (1,)
        if kind == "ortho":
            ortho(sc, cam, st, a)
        else:
            persp(sc, cam, st, **a)
        shot(sc, os.path.join(OUT, fn))
    log("DONE", which)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        log("FAILED", e, traceback.format_exc())
