"""Draws the transparent PNG overlays for the assembly video: title, build-schedule panel per step, end card."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
plan = json.load(open(sys.argv[1])); OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FR = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
DJ = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f = lambda p, s: ImageFont.truetype(p, s)
YEL = (246, 184, 0, 255); PANEL = (14, 18, 26, 205); WHITE = (255, 255, 255, 255)
steps = plan["steps"]; N = len(steps)


def panel(d, cur, done_all=False):
    x0, y0, x1 = 1400, 70, 1870
    rh = 44
    y1 = y0 + 96 + N * rh + 34
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=PANEL)
    d.text((x0 + 26, y0 + 22), "BUILD SCHEDULE", font=f(FB, 26), fill=YEL)
    d.text((x0 + 26, y0 + 56), "Parametric mobile crane  |  Revit family", font=f(FR, 18), fill=(190, 195, 205, 255))
    for i, s in enumerate(steps):
        y = y0 + 96 + i * rh
        k = i + 1
        done = done_all or k < cur
        now = (k == cur) and not done_all
        if now:
            d.rounded_rectangle((x0 + 12, y - 2, x1 - 12, y + rh - 6), 10, fill=YEL)
        tc = (20, 20, 20, 255) if now else ((200, 205, 212, 255) if done else (120, 126, 138, 255))
        cx, cy = x0 + 42, y + (rh - 8) // 2
        if done:
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=(70, 170, 95, 255))
            d.text((cx, cy + 1), "✓", font=f(DJ, 18), fill=WHITE, anchor="mm")
        else:
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=tc, width=2, fill=(20, 20, 20, 255) if now else None)
            d.text((cx, cy), str(k), font=f(FB, 14), fill=YEL if now else tc, anchor="mm")
        d.text((x0 + 68, cy), s["title"], font=f(FS if now else FR, 19), fill=tc, anchor="lm")
    # progress bar
    frac = 1.0 if done_all else (cur - 1) / float(N)
    by = y1 - 22
    d.rounded_rectangle((x0 + 26, by, x1 - 26, by + 8), 4, fill=(60, 66, 78, 255))
    if frac > 0:
        d.rounded_rectangle((x0 + 26, by, x0 + 26 + int((x1 - x0 - 52) * frac), by + 8), 4, fill=(70, 170, 95, 255))


def caption(d, head, title, sub):
    tw = max(d.textlength(title, font=f(FB, 46)), d.textlength(sub, font=f(FR, 25)), 420)
    x0, y0 = 60, 862
    d.rounded_rectangle((x0, y0, x0 + tw + 64, y0 + 160), 16, fill=PANEL)
    d.rectangle((x0, y0 + 16, x0 + 8, y0 + 144), fill=YEL)
    d.text((x0 + 34, y0 + 20), head, font=f(FB, 22), fill=YEL)
    d.text((x0 + 34, y0 + 50), title, font=f(FB, 46), fill=WHITE)
    d.text((x0 + 34, y0 + 112), sub, font=f(FR, 25), fill=(205, 210, 218, 255))


def save(im, name):
    im.save(os.path.join(OUT, name))


im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
caption(d, "REVIT FAMILY  |  ASSEMBLY SEQUENCE", "PARAMETRIC MOBILE CRANE", "14 build steps  |  388 native Revit solids  |  every part parametric")
save(im, "ov_title.png")

for s in steps:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    panel(d, s["step"])
    caption(d, "STEP %02d / %02d" % (s["step"], N), s["title"], s["sub"])
    save(im, "ov_step_%02d.png" % s["step"])

im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((1560, 70, 1870, 140), 16, fill=PANEL)
d.ellipse((1584, 89, 1616, 121), fill=(70, 170, 95, 255))
d.text((1600, 106), "\u2713", font=f(DJ, 22), fill=WHITE, anchor="mm")
d.text((1632, 105), "14 / 14 steps done", font=f(FS, 22), fill=WHITE, anchor="lm")
caption(d, "ASSEMBLY COMPLETE", "Parametric mobile crane", "388 solids  |  161 parameters  |  70/70 checks passed  |  0 clashes")
save(im, "ov_complete.png")
print(sorted(os.listdir(OUT)))
