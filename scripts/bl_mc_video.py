# -*- coding: utf-8 -*-
"""Blender 5.x VSE: rendered frames + PNG overlays -> MobileCrane_Assembly_<n>s_1080p.mp4 (H.264, 24 fps, no audio).

blender -b --factory-startup --python bl_mc_video.py
"""
import bpy, os, json

PD = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027\06_product\MobileCrane_Revit_Family"
AD = os.path.join(PD, "assembly")
FR = os.path.join(AD, "frames")
OV = os.path.join(AD, "overlays")
OUTD = os.path.join(PD, "video")
LOG = os.path.join(AD, "bl_video.log")
XF = 6


def log(*a):
    with open(LOG, "a") as fh:
        fh.write(" ".join(str(x) for x in a) + "\n")


def strips(se):
    return se.strips if hasattr(se, "strips") else se.sequences


def alpha_keys(s, pts):
    for f, v in pts:
        s.blend_alpha = v
        s.keyframe_insert("blend_alpha", frame=f)


def overlay(se, name, a, b, ch, fin=XF, fout=XF):
    s = strips(se).new_image(name=name, filepath=os.path.join(OV, name), channel=ch, frame_start=a)
    s.frame_final_duration = b - a + 1
    s.blend_type = "ALPHA_OVER"
    alpha_keys(s, [(a, 0.0 if fin else 1.0), (a + fin, 1.0), (b - fout, 1.0), (b, 0.0 if fout else 1.0)])
    return s


def main():
    plan = json.load(open(os.path.join(AD, "assembly_plan.json")))
    tl = plan["timeline"]
    last = tl["last"]
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    sc.render.fps = 24
    sc.view_settings.view_transform = "Standard"
    se = sc.sequence_editor_create()
    files = ["f_%04d.png" % i for i in range(1, last + 1)]
    missing = [x for x in files if not os.path.exists(os.path.join(FR, x))]
    if missing:
        log("missing frames", len(missing), missing[:5])
        return
    s = strips(se).new_image(name="frames", filepath=os.path.join(FR, files[0]), channel=1, frame_start=1)
    for x in files[1:]:
        s.elements.append(x)
    overlay(se, "ov_title.png", 1, tl["shatter"][1] + 18, 3, fin=0)
    for st in plan["steps"]:
        a = st["start"] - (XF if st["step"] > 1 else 0)
        overlay(se, "ov_step_%02d.png" % st["step"], a, st["end"], 3 + (st["step"] % 2))
    overlay(se, "ov_complete.png", tl["assembled"] - XF, last, 5, fout=0)
    try:
        c = strips(se).new_effect(name="black", type="COLOR", channel=7, frame_start=1, length=last)
    except TypeError:
        c = strips(se).new_effect(name="black", type="COLOR", channel=7, frame_start=1, frame_end=last + 1)
    c.color = (0, 0, 0)
    c.blend_type = "ALPHA_OVER"
    alpha_keys(c, [(1, 1.0), (12, 0.0), (last - 14, 0.0), (last, 1.0)])
    sc.frame_start, sc.frame_end = 1, last
    r = sc.render
    try:
        r.image_settings.media_type = "VIDEO"
    except Exception as e:
        log("media_type", e)
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.gopsize = 24
    r.ffmpeg.audio_codec = "NONE"
    if not os.path.isdir(OUTD):
        os.makedirs(OUTD)
    r.filepath = os.path.join(OUTD, "MobileCrane_Assembly_%ds_1080p.mp4" % int(round(last / 24.0)))
    r.use_file_extension = False
    log("render frames", last, r.filepath)
    bpy.ops.render.render(animation=True)
    log("DONE video")


try:
    main()
except Exception as e:
    import traceback
    log("ERROR", e, traceback.format_exc())
