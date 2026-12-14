# -*- coding: utf-8 -*-
"""Part C: parametric 4-axle all-terrain mobile crane family (EZ_MobileCrane.rfa, v3).

Reference: LTM 1090-4.2 class crane (probable identity of the supplied scale model), brochure page 3
dimension drawing. Verified / estimated / assumed values are listed in MobileCrane_Dimensional_Spec.md.

Architecture (all nested families are work-plane based with "Always vertical" OFF, which is what lets a
nested instance follow a rotating reference line):

  EZ_MobileCrane (host, world frame, origin = slew centre at ground, +X = driving direction)
    carrier geometry (chassis, deck, cab, glazing, lights, mirrors, steps, ladders, engine housing,
                      axles, slewing ring) driven by reference planes + labelled dimensions
    8 x EZMC_Wheel        hosted on the track planes, locked to the axle planes and the axle height plane
    4 x EZMC_Outrigger    locked to the outrigger beam planes; reach / support height / pad size per corner
    slew reference line   angular dimension = SlewDim (from SlewAngle)
    1 x EZMC_Superstructure hosted on the slew reference line (rotates with it)
          turntable, machinery housing, counterweight, ballast, operator cab, pivot lugs, railing, winch
          luff reference line (angle = BoomAngle) -> EZMC_Boom (base + 6 telescopic sections + cable)
                                                       -> EZMC_BoomHead (sheaves), locked to the tip plane
          cylinder reference line (pinned to base and boom eye planes) -> EZMC_LuffCylinder (length by formula)
          hoist rope falls (tip planes, hook height) -> EZMC_HookBlock (sheaves, hook)
  EZ_Envelope_Visual rings: tail swing disc and hook reach ring (hide before IFC export).

Run INSIDE Revit 2025:
    p = r"D:\\BIM TWIN RESEARCH\\PAPER_LLM_EXCLUSION_ZONES_AutCon2027\\05_code\\partC\\build_ez_mobilecrane_v3.py"
    g = {"__revit__": __revit__, "__name__": "ez"}; exec(compile(open(p).read(), p, "exec"), g)
    for line in g["build_mobile_crane"](): print(line)
"""
import os
import math
import clr
from Autodesk.Revit import DB

V3 = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027\05_code\partC\build_ez_towercrane_v3.py"
exec(compile(open(V3).read(), V3, "exec"), globals())

MATERIALS.update({
    "EZMC_Yellow_Paint": (240, 178, 0, 0), "EZMC_Chassis_DarkGrey": (58, 60, 64, 0),
    "EZMC_Tyre_Black": (22, 22, 24, 0), "EZMC_Rim_Grey": (92, 96, 102, 0),
    "EZMC_Warning_White": (238, 238, 232, 0), "EZMC_Telescope_Grey": (150, 155, 162, 0),
    "EZMC_Cylinder_Chrome": (205, 210, 215, 0), "EZMC_Steel_Cable": (95, 98, 102, 0),
    "EZMC_Stabilizer": (200, 40, 35, 0), "EZMC_Glass": (60, 95, 120, 55),
    "EZMC_Ladder_Handrail": (120, 122, 126, 0), "EZMC_Hook": (200, 30, 30, 0),
    "EZMC_Counterweight_Grey": (80, 82, 86, 0), "EZMC_Light_White": (245, 245, 235, 0),
    "EZMC_Light_Amber": (255, 150, 0, 0), "EZMC_Light_Red": (210, 20, 20, 0),
})
SHINY = {"EZMC_Cylinder_Chrome": (128, 95), "EZMC_Glass": (120, 90), "EZMC_Rim_Grey": (90, 60),
         "EZMC_Steel_Cable": (80, 50), "EZMC_Yellow_Paint": (64, 45)}

MC3 = {"EZ_MakeModel": "Liebherr LTM 1090-4.2 class (probable identity of the reference model)",
       "EZ_SourceRef": "LTM 1090-4.2 brochure p.3 (dimension drawing), pp.8, 24-25",
       "EZ_HasAntiDropDevice": 0, "EZ_TurningRadius": 0.0, "EZ_CabEyeHeight": 3.45}

TELE_LEN = 10.15      # m, length of each telescopic section (estimated)
TELE_MAX = 8.1        # m, max extension per section = (60.0 - 11.4) / 6 (brochure boom range)
BASE_END = 10.4       # m, base section front end from the pivot (estimated)
HEAD_LEN = 0.95       # m, boom head length (estimated)
SHEAVE_X = 0.65       # m, head sheave centre from the last section end
SHEAVE_Y = -0.15      # m, head sheave centre below the boom axis
SHEAVE_R = 0.30       # m
STOWED = 1.14         # m, outrigger pad-centre position when stowed: jack outer face 1.27 m, inside the 2.55 m width
START0 = 0.05         # m, retracted start of telescopic section 1 from the pivot
HOOK_DX = 0.095       # m, hook block centre ahead of the sheave centre (between the two rope falls)
EYE_S, EYE_N = 6.0, 0.65   # m, luffing cylinder eye on the boom: along / below the axis
ft = lambda v: DB.UnitUtils.ConvertFromInternalUnits(v, DB.UnitTypeId.Meters)
LOGFILE = os.path.join(ROOT, r"05_code\partC\mc3_build_log.txt")


def log(*a):
    import System
    line = " ".join([str(x) for x in a])
    LOG.append(line)
    try:
        System.IO.File.AppendAllText(LOGFILE, line + "\n")
    except Exception:
        pass


# ====================================================================== generic helpers
def setup_mats(f):
    for n, (sh, sm) in SHINY.items():
        m = f.doc.GetElement(f.mats[n])
        m.Shininess = sh
        m.Smoothness = sm


def wpb(f):
    f.doc.OwnerFamily.get_Parameter(DB.BuiltInParameter.FAMILY_WORK_PLANE_BASED).Set(1)
    p = f.doc.OwnerFamily.get_Parameter(DB.BuiltInParameter.FAMILY_ALWAYS_VERTICAL)
    if p is not None:
        p.Set(0)


def matp(f, name, default):
    p = f.fm.get_Parameter(name)
    if p is None:
        p = f.fm.AddParameter(name, DB.GroupTypeId.Materials, DB.SpecTypeId.Reference.Material, True)
    f.fm.Set(p, f.mats[default])
    return name


def own(f, name, formula=None, value=None, group=None):
    return f.own(name, formula, value, None, group)


def angle(f, name, deg=None, formula=None, group=None):
    p = f.fm.get_Parameter(name)
    if p is None:
        p = f.fm.AddParameter(name, group or DB.GroupTypeId.Constraints, DB.SpecTypeId.Angle, True)
    if deg is not None:
        f.fm.Set(p, math.radians(deg))
    if formula:
        f.fm.SetFormula(p, formula)
    f.doc.Regenerate()
    return p


_AT = [0]


def rp(f, axis, name, base=None, sign=1):
    """Reference plane at base + sign * value(name) along axis, with a dimension labelled name."""
    key = (axis, name, base.Id.IntegerValue if base is not None else 0, sign)
    if key in f.planes:
        return f.planes[key]
    v = f.val(name)
    _AT[0] += 1
    at = 20 + (_AT[0] % 40) * 0.6
    if axis == "x":
        b = base or f.cLR
        b0 = ft(b.BubbleEnd.X)
        c = b0 + sign * v
        pl = f.fc.NewReferencePlane(V(c, -80, 0), V(c, 80, 0), DB.XYZ.BasisZ, f.plan)
        view, line = f.plan, DB.Line.CreateBound(V(min(b0, c), -at, 0), V(max(b0, c) + 0.001, -at, 0))
    elif axis == "y":
        b = base or f.cFB
        b0 = ft(b.BubbleEnd.Y)
        c = b0 + sign * v
        pl = f.fc.NewReferencePlane(V(-80, c, 0), V(80, c, 0), DB.XYZ.BasisZ, f.plan)
        view, line = f.plan, DB.Line.CreateBound(V(-at, min(b0, c), 0), V(-at, max(b0, c) + 0.001, 0))
    else:
        b = base or f.cZ
        b0 = ft(b.BubbleEnd.Z)
        c = b0 + sign * v
        pl = f.fc.NewReferencePlane(V(-80, 0, c), V(80, 0, c), DB.XYZ.BasisY, f.front)
        view, line = f.front, DB.Line.CreateBound(V(-at, 0, min(b0, c)), V(-at, 0, max(b0, c) + 0.001))
    f.doc.Regenerate()
    ra = DB.ReferenceArray()
    ra.Append(b.GetReference())
    ra.Append(pl.GetReference())
    d = f.fc.NewDimension(view, line, ra)
    d.FamilyLabel = f.fm.get_Parameter(name)
    pl.Name = "%s_%s%s" % (axis, name, "" if sign > 0 else "_neg") if base is None else "%s_%s_rel%d" % (axis, name, b.Id.IntegerValue)
    f.planes[key] = pl
    return pl


def _c(v, axis):
    if isinstance(v, DB.ReferencePlane):
        return ft(getattr(v.BubbleEnd, axis.upper()))
    return float(v)


def pbox(f, label, xs, ys, zs, mat):
    """Box: x/y sides are numbers or reference planes (faces get locked to the planes),
    z bottom/top are numbers or parameter names (extrusion start/end)."""
    x0, x1 = _c(xs[0], "x"), _c(xs[1], "x")
    y0, y1 = _c(ys[0], "y"), _c(ys[1], "y")
    z0p = zs[0] if isinstance(zs[0], str) else None
    z1p = zs[1] if isinstance(zs[1], str) else None
    z0 = f.val(z0p) if z0p else float(zs[0])
    z1 = f.val(z1p) if z1p else float(zs[1])
    f.box(label, x0, x1, y0, y1, z0, z1, mat, z0p=z0p, z1p=z1p)
    if isinstance(xs[1], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisX, xs[1])
    if isinstance(xs[0], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisX.Negate(), xs[0])
    if isinstance(ys[1], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisY, ys[1])
    if isinstance(ys[0], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisY.Negate(), ys[0])
    return f.solids[label]


def _loop(pts):
    ca = DB.CurveArray()
    for i in range(len(pts)):
        ca.Append(DB.Line.CreateBound(pts[i], pts[(i + 1) % len(pts)]))
    return ca


def axial(f, label, axis, prof, a0, a1, mat):
    """Extrusion along +X (axis 'x', profile in y,z) or +Y (axis 'y', profile in x,z).
    prof: list of loops, each a list of 2D points, or ('circle', r). a0/a1: numbers or parameter names."""
    n = DB.XYZ.BasisX if axis == "x" else DB.XYZ.BasisY
    sp = f.sketch_plane(n, DB.XYZ.Zero)
    caa = DB.CurveArrArray()
    for loop in prof:
        if loop[0] == "oval":
            caa.Append(oval_array(loop[1], loop[2], loop[3]))
        elif loop[0] == "circle":
            if axis == "x":
                caa.Append(f._circle(DB.XYZ.Zero, loop[1], DB.XYZ.BasisY, DB.XYZ.BasisZ))
            else:
                caa.Append(f._circle(DB.XYZ.Zero, loop[1], DB.XYZ.BasisX, DB.XYZ.BasisZ))
        else:
            if axis == "x":
                caa.Append(_loop([V(0, u, w) for u, w in loop]))
            else:
                caa.Append(_loop([V(u, 0, w) for u, w in loop]))
    ext = f.fc.NewExtrusion(True, caa, sp, M(1.0))
    s0 = f.val(a0) if isinstance(a0, str) else float(a0)
    s1 = f.val(a1) if isinstance(a1, str) else float(a1)
    ext.get_Parameter(DB.BuiltInParameter.EXTRUSION_END_PARAM).Set(M(s1))
    ext.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(M(s0))
    return f._finish_solid(ext, label, mat, a0 if isinstance(a0, str) else None, a1 if isinstance(a1, str) else None)


def oval_array(w, a, rc):
    """Telescopic boom section profile in the boom's (Y up, Z lateral) plane: flat top with rounded corners,
    straight sides down to the axis, half-ellipse bottom (lateral half-width w, depth a). Same as the top height,
    so the section keeps its overall height of 2a."""
    P = lambda u, l: V(0, u, l)
    c = 0.70710678
    ca = DB.CurveArray()
    ca.Append(DB.Line.CreateBound(P(a, -w + rc), P(a, w - rc)))
    ca.Append(DB.Arc.Create(P(a, w - rc), P(a - rc, w), P(a - rc + rc * c, w - rc + rc * c)))
    ca.Append(DB.Line.CreateBound(P(a - rc, w), P(0, w)))
    el = DB.Ellipse.CreateCurve(DB.XYZ.Zero, M(w), M(a), DB.XYZ.BasisZ, DB.XYZ.BasisY, math.pi, 2 * math.pi)
    ca.Append(el.CreateReversed())
    ca.Append(DB.Line.CreateBound(P(0, -w), P(a - rc, -w)))
    ca.Append(DB.Arc.Create(P(a - rc, -w), P(a, -w + rc), P(a - rc + rc * c, -w + rc - rc * c)))
    return ca


def poly_z(f, label, pts, z0, z1, mat):
    """Plan polygon (x, y) extruded along z from z0 to z1 (numbers)."""
    sp = f.sketch_plane(DB.XYZ.BasisZ, DB.XYZ.Zero)
    caa = DB.CurveArrArray()
    caa.Append(_loop([V(x, y, 0) for x, y in pts]))
    ext = f.fc.NewExtrusion(True, caa, sp, M(z1))
    ext.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(M(z0))
    return f._finish_solid(ext, label, mat)


def lprism(f, label, pts, ys, mat, locks=()):
    """Side-profile polygon (x, z) extruded across y. ys: numbers or reference planes (faces get locked).
    locks: (normal, plane) pairs for the profile's axis-aligned faces, so the shape flexes with the planes."""
    y0, y1 = _c(ys[0], "y"), _c(ys[1], "y")
    f.prism_xz(label, pts, y0, y1, mat)
    if isinstance(ys[1], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisY, ys[1])
    if isinstance(ys[0], DB.ReferencePlane):
        f.lock(label, DB.XYZ.BasisY.Negate(), ys[0])
    for n, pl in locks:
        f.lock(label, n, pl)
    return f.solids[label]


XP, XN, ZP = DB.XYZ.BasisX, DB.XYZ.BasisX.Negate(), DB.XYZ.BasisZ


def arc_pts(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / float(n))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / float(n)))) for i in range(n + 1)]


def rect(u0, u1, w0, w1):
    return [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]


def ring_disc(f, label, rparams, z0p, z1p, mat):
    """Circle(s) centred on the origin in plan (outer, optional inner), radii labelled with parameters,
    extruded along z from z0p to z1p (parameter names)."""
    sp = f.sketch_plane(DB.XYZ.BasisZ, DB.XYZ.Zero)
    caa = DB.CurveArrArray()
    radii = [f.val(r) for r in rparams]
    for r in radii:
        caa.Append(f._circle(DB.XYZ.Zero, r, DB.XYZ.BasisX, DB.XYZ.BasisY))
    ext = f.fc.NewExtrusion(True, caa, sp, M(1.0))
    ext.get_Parameter(DB.BuiltInParameter.EXTRUSION_END_PARAM).Set(M(f.val(z1p)))
    ext.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(M(f.val(z0p)))
    f.doc.Regenerate()
    curves = [f.doc.GetElement(i) for i in ext.Sketch.GetAllElements()]
    curves = [c for c in curves if isinstance(c, DB.CurveElement) and isinstance(c.GeometryCurve, DB.Arc)]
    done = set()
    for c in curves:
        rr = ft(c.GeometryCurve.Radius)
        for name, r in zip(rparams, radii):
            if abs(rr - r) < 0.002 and name not in done:
                d = f.fc.NewRadialDimension(f.plan, c.GeometryCurve.Reference, V(rr * 0.7, rr * 0.7, 0))
                d.FamilyLabel = f.fm.get_Parameter(name)
                done.add(name)
    return f._finish_solid(ext, label, mat, z0p, z1p)


def assoc(f, inst, nested_name, host_name):
    p = inst.LookupParameter(nested_name)
    if p is None:
        raise Exception("nested parameter %s missing" % nested_name)
    f.fm.AssociateElementParameterToFamilyParameter(p, f.fm.get_Parameter(host_name))


def lock_ref(f, inst, rtype, plane, view):
    f.doc.Regenerate()
    r = list(inst.GetReferences(rtype))[0]
    a = f.fc.NewAlignment(view, plane.GetReference(), r)
    a.IsLocked = True


LR = DB.FamilyInstanceReferenceType.CenterLeftRight
FB = DB.FamilyInstanceReferenceType.CenterFrontBack


def sref(f, uid, k):
    return DB.Reference.ParseFromStableRepresentation(f.doc, "%s:%d:SURFACE" % (uid, k))


def lref(f, uid):
    return DB.Reference.ParseFromStableRepresentation(f.doc, "%s:0:LINEAR" % uid)


def ref_line(f, p0, p1, normal):
    sp = DB.SketchPlane.Create(f.doc, DB.Plane.CreateByNormalAndOrigin(normal, p0))
    mc = f.fc.NewModelCurve(DB.Line.CreateBound(p0, p1), sp)
    mc.ChangeToReferenceLine()
    f.doc.Regenerate()
    return mc


def pin(f, view, plane_ref, line_elem, end):
    a = f.fc.NewAlignment(view, plane_ref, line_elem.GeometryCurve.GetEndPointReference(end))
    a.IsLocked = True


def nested(name):
    f = Fam(name)
    wpb(f)
    setup_mats(f)
    return f


# ====================================================================== nested: wheel
def wheel_family():
    """Local Z = axle axis (the host places it on a vertical track plane). Origin = wheel centre."""
    f = nested("EZMC_Wheel")
    T, R = matp(f, "TyreMaterial", "EZMC_Tyre_Black"), matp(f, "RimMaterial", "EZMC_Rim_Grey")
    own(f, "TyreDiameter", value=1.48)
    own(f, "TyreWidth", value=0.445)
    own(f, "TyreRadius", "TyreDiameter / 2")
    own(f, "RimRadius", "TyreDiameter * 0.31")
    own(f, "HubRadius", value=0.19)
    own(f, "TyreHalfW", "TyreWidth / 2")
    own(f, "TyreHalfWn", "0 m - TyreHalfW")
    own(f, "RimHalfW", "TyreWidth / 2 - 0.03 m")
    own(f, "RimHalfWn", "0 m - RimHalfW")
    own(f, "HubHalfW", "TyreWidth / 2 + 0.025 m")
    own(f, "HubHalfWn", "0 m - HubHalfW")
    own(f, "TreadInR", "TyreRadius - 0.03 m")          # tread depth 30 mm, stepped shoulders
    own(f, "RimInR", "RimRadius - 0.06 m")             # rim barrel thickness
    own(f, "ShoulderW", "TyreHalfW - 0.04 m")
    own(f, "ShoulderWn", "0 m - ShoulderW")
    for nm, v in (("Groove1", 0.045), ("Groove2", 0.07)):
        own(f, nm, value=v)
        own(f, nm + "n", "0 m - %s" % nm)
    own(f, "DishHalfW", "RimHalfW - 0.08 m")           # recessed wheel disc
    own(f, "DishHalfWn", "0 m - DishHalfW")
    own(f, "NutOut", "RimHalfW - 0.05 m")
    own(f, "NutOutn", "0 m - NutOut")
    ring_disc(f, "tyre_carcass", ["TreadInR", "RimRadius"], "TyreHalfWn", "TyreHalfW", T)
    ring_disc(f, "tread_a", ["TyreRadius", "TreadInR"], "ShoulderWn", "Groove2n", T)
    ring_disc(f, "tread_b", ["TyreRadius", "TreadInR"], "Groove1n", "Groove1", T)
    ring_disc(f, "tread_c", ["TyreRadius", "TreadInR"], "Groove2", "ShoulderW", T)
    ring_disc(f, "rim_barrel", ["RimRadius", "RimInR"], "RimHalfWn", "RimHalfW", R)
    ring_disc(f, "rim_disc", ["RimInR", "HubRadius"], "DishHalfWn", "DishHalfW", R)
    ring_disc(f, "hub", ["HubRadius"], "HubHalfWn", "HubHalfW", R)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        cx, cy = 0.255 * math.cos(a), 0.255 * math.sin(a)
        zcyl(f, "nut_o%d" % i, cx, cy, 0.022, "DishHalfW", "NutOut", R)
        zcyl(f, "nut_i%d" % i, cx, cy, 0.022, "NutOutn", "DishHalfWn", R)
    return f


# ====================================================================== nested: outrigger jack (round)
def jack_family():
    """Hydraulic jack: round barrel with red and white warning bands, chrome rod, square pad.
    Z up, origin = jack axis at ground level."""
    f = nested("EZMC_Jack")
    B = matp(f, "BarrelMaterial", "EZMC_Stabilizer")
    W = matp(f, "StripeMaterial", "EZMC_Warning_White")
    Rd = matp(f, "RodMaterial", "EZMC_Cylinder_Chrome")
    P = matp(f, "PadMaterial", "EZMC_Tyre_Black")
    own(f, "PadSize", value=0.5)
    own(f, "PadThickness", value=0.1)
    own(f, "SupportHeight", value=0.45)
    yesno(f, "PadVisible", 1)
    own(f, "PadHalf", "PadSize / 2")
    own(f, "BarrelR", value=0.13)
    own(f, "CapR", value=0.10)
    own(f, "RodR", value=0.075)
    zs = [0.55, 0.68, 0.81, 0.94, 1.07, 1.20, 1.33, 1.46]
    for z in zs + [1.50]:
        own(f, "Z%03d" % int(round(z * 100)), value=z)
    own(f, "PadTop", "if(SupportHeight > 0.55 m - PadThickness, PadThickness, 0.55 m - SupportHeight)")
    own(f, "PadBottom", "PadTop - PadThickness")
    for i in range(len(zs) - 1):
        ring_disc(f, "jack_band%d" % i, ["BarrelR"], "Z%03d" % int(round(zs[i] * 100)),
                  "Z%03d" % int(round(zs[i + 1] * 100)), B if i % 2 == 0 else W)
    ring_disc(f, "jack_cap", ["CapR"], "Z146", "Z150", B)
    ring_disc(f, "jack_rod", ["RodR"], "PadTop", "Z055", Rd)
    pxp, pxm = rp(f, "x", "PadHalf", None, 1), rp(f, "x", "PadHalf", None, -1)
    pyp, pym = rp(f, "y", "PadHalf", None, 1), rp(f, "y", "PadHalf", None, -1)
    pad = pbox(f, "pad", (pxm, pxp), (pym, pyp), ("PadBottom", "PadTop"), P)
    vis(f, pad, "PadVisible")
    return f


def outrigger_family(jack_path):
    """Local +Y = outward from the carrier centreline, X along the carrier. Origin on the centreline at ground."""
    f = nested("EZMC_Outrigger")
    H = matp(f, "HousingMaterial", "EZMC_Yellow_Paint")
    B = matp(f, "BeamMaterial", "EZMC_Stabilizer")
    Rd = matp(f, "RodMaterial", "EZMC_Cylinder_Chrome")
    P = matp(f, "PadMaterial", "EZMC_Tyre_Black")
    J = matp(f, "JackMaterial", "EZMC_Stabilizer")
    own(f, "Reach", value=3.65)                      # pad centre from the carrier centreline
    own(f, "PadSize", value=0.5)
    own(f, "PadThickness", value=0.1)
    own(f, "SupportHeight", value=0.45)              # visible jack rod (jack extension)
    yesno(f, "PadVisible", 1)                        # pads are carried separately for road travel
    own(f, "BeamEnd", "Reach - 0.13 m")
    # housing: rectangular tube along +y (outboard of the chassis rails), beam slides inside it
    axial(f, "housing", "y", [rect(-0.22, 0.22, 1.0, 1.4), rect(-0.17, 0.17, 1.04, 1.36)], 0.60, 1.00, H)
    axial(f, "beam", "y", [rect(-0.15, 0.15, 1.06, 1.34)], 0.65, "BeamEnd", B)
    pR = rp(f, "y", "Reach")
    jsym = load_nested(f, jack_path)
    lvl = DB.FilteredElementCollector(f.doc).OfClass(DB.Level).FirstElement()
    j = f.fc.NewFamilyInstance(lvl.GetPlaneReference(), V(0, f.val("Reach"), 0), DB.XYZ.BasisX, jsym)
    f.doc.Regenerate()
    lock_ref(f, j, FB, pR, f.plan)
    for a_, b_ in (("PadSize", "PadSize"), ("PadThickness", "PadThickness"), ("SupportHeight", "SupportHeight"),
                   ("PadVisible", "PadVisible"), ("BarrelMaterial", J), ("RodMaterial", Rd), ("PadMaterial", P)):
        assoc(f, j, a_, b_)
    f.solids["jack"] = j
    return f


# ====================================================================== nested: boom head
def boom_head_family():
    """Boom frame: X along the boom, Y up (perpendicular), Z lateral. Origin = front end of the last section."""
    f = nested("EZMC_BoomHead")
    S = matp(f, "PaintMaterial", "EZMC_Yellow_Paint")
    R = matp(f, "SheaveMaterial", "EZMC_Rim_Grey")
    plate = [(0.0, 0.40), (0.40, 0.40)] + arc_pts(SHEAVE_X, SHEAVE_Y, 0.33, 62, -112, 10) + [(0.20, -0.48), (0.0, -0.36)]
    poly_z(f, "plate_l", plate, 0.26, 0.32, S)
    poly_z(f, "plate_r", plate, -0.32, -0.26, S)
    f.box("sheave_guard", 0.40, 0.70, 0.30, 0.38, -0.24, 0.24, S)
    Wt = matp(f, "StripeMaterial", "EZMC_Warning_White")
    Rs = matp(f, "WarningMaterial", "EZMC_Stabilizer")
    for i, a in enumerate([0.0, 0.09, 0.18, 0.27]):      # diagonal warning bands on the outer faces of the plates
        band = [(a, 0.30), (a + 0.09, 0.30), (a + 0.09 + 0.25, -0.30), (a + 0.25, -0.30)]
        poly_z(f, "stripe_l%d" % i, band, 0.32, 0.326, Rs if i % 2 == 0 else Wt)
        poly_z(f, "stripe_r%d" % i, band, -0.326, -0.32, Rs if i % 2 == 0 else Wt)
    f.box("top_plate", 0, HEAD_LEN, 0.38, 0.42, -0.26, 0.26, S)
    for i, (z0, z1) in enumerate([(-0.22, -0.14), (-0.04, 0.04), (0.14, 0.22)]):
        f.cyl_z("sheave%d" % i, SHEAVE_X, SHEAVE_Y, SHEAVE_R, z0, z1, R)
    f.cyl_z("pin_l", SHEAVE_X, SHEAVE_Y, 0.06, 0.32, 0.36, R)
    f.cyl_z("pin_r", SHEAVE_X, SHEAVE_Y, 0.06, -0.36, -0.32, R)
    return f


# ====================================================================== nested: hook block
HOOK = [(-0.07, -1.30), (0.07, -1.30), (0.07, -1.45), (0.16, -1.52), (0.22, -1.65), (0.20, -1.80), (0.10, -1.90),
        (-0.05, -1.92), (-0.17, -1.85), (-0.22, -1.72), (-0.20, -1.62), (-0.12, -1.62), (-0.12, -1.72),
        (-0.07, -1.80), (0.02, -1.82), (0.10, -1.76), (0.12, -1.66), (0.06, -1.56), (-0.07, -1.48)]


def hook_block_family():
    """Z up; origin = top of the block where the rope falls enter."""
    f = nested("EZMC_HookBlock")
    S = matp(f, "PaintMaterial", "EZMC_Yellow_Paint")
    R = matp(f, "SheaveMaterial", "EZMC_Rim_Grey")
    Hk = matp(f, "HookMaterial", "EZMC_Hook")
    f.box("crosshead_top", -0.30, 0.30, -0.17, 0.17, -0.12, 0.0, S)
    side = [(-0.30, -0.12), (0.30, -0.12), (0.38, -0.25)] + \
        [(0.38 * math.cos(math.radians(t)), -0.5 + 0.45 * math.sin(math.radians(t))) for t in range(0, -181, -15)] + [(-0.38, -0.25)]
    Bd = matp(f, "BodyMaterial", "EZMC_Chassis_DarkGrey")
    Wt = matp(f, "StripeMaterial", "EZMC_Warning_White")
    Rs = matp(f, "WarningMaterial", "EZMC_Stabilizer")
    f.prism_xz("side_l", side, 0.17, 0.23, Bd)
    f.prism_xz("side_r", side, -0.23, -0.17, Bd)
    for i, a in enumerate([-0.08, 0.01, 0.10, 0.19, 0.28]):
        band = [(a, -0.15), (a + 0.09, -0.15), (a + 0.09 - 0.30, -0.45), (a - 0.30, -0.45)]
        f.prism_xz("stripe_l%d" % i, band, 0.23, 0.236, Rs if i % 2 == 0 else Wt)
        f.prism_xz("stripe_r%d" % i, band, -0.236, -0.23, Rs if i % 2 == 0 else Wt)
    f.box("crosshead_bot", -0.25, 0.25, -0.23, 0.23, -1.05, -0.95, S)
    f.wheel("sheave_a", 0.0, -0.5, 0.30, -0.13, -0.05, R)
    f.wheel("sheave_b", 0.0, -0.5, 0.30, 0.05, 0.13, R)
    f.cyl_z("shank", 0, 0, 0.07, -1.30, -1.05, Hk)
    f.prism_xz("hook", HOOK, -0.06, 0.06, Hk)
    f.box("latch", -0.20, -0.12, -0.015, 0.015, -1.62, -1.50, R)
    return f


# ====================================================================== nested: luffing cylinder
def luff_cylinder_family():
    """X along the cylinder axis from the base eye. Hosted on the cylinder reference line."""
    f = nested("EZMC_LuffCylinder")
    S = matp(f, "BarrelMaterial", "EZMC_Yellow_Paint")
    Rd = matp(f, "RodMaterial", "EZMC_Cylinder_Chrome")
    own(f, "CylinderLength", value=4.0)
    own(f, "BarrelLength", value=2.4)
    own(f, "RodStart", "BarrelLength - 0.3 m")
    own(f, "CollarStart", "BarrelLength - 0.14 m")
    axial(f, "barrel", "x", [("circle", 0.18), ("circle", 0.115)], 0.0, "BarrelLength", S)
    axial(f, "rod", "x", [("circle", 0.10)], "RodStart", "CylinderLength", Rd)
    axial(f, "barrel_collar", "x", [("circle", 0.21), ("circle", 0.18)], "CollarStart", "BarrelLength", S)
    f.box("base_eye", -0.12, 0.0, -0.15, 0.15, -0.18, 0.18, S)
    return f


# ====================================================================== nested: boom (base + 6 telescopic sections)
def boom_family(head_path):
    """X along the boom from the pivot, Y up (perpendicular), Z lateral."""
    f = nested("EZMC_Boom")
    S = matp(f, "PaintMaterial", "EZMC_Yellow_Paint")
    C = matp(f, "CableMaterial", "EZMC_Steel_Cable")
    R = matp(f, "SheaveMaterial", "EZMC_Rim_Grey")
    Tg = matp(f, "TelescopeMaterial", "EZMC_Telescope_Grey")
    for k in range(1, 7):
        own(f, "Tele%dExt" % k, value=3.1, group=DB.GroupTypeId.Constraints)
    own(f, "Start1", "%.2f m + Tele1Ext" % START0)
    for k in range(2, 7):
        own(f, "Start%d" % k, "Start%d + 0.05 m + Tele%dExt" % (k - 1, k))
    for k in range(1, 7):
        own(f, "End%d" % k, "Start%d + %.2f m" % (k, TELE_LEN))
    own(f, "CableEnd", "End6 + 0.6 m")
    t = 0.02
    for k in range(1, 7):
        own(f, "Collar%d" % k, "End%d - 0.15 m" % k)
    for k in range(0, 7):
        hy, hz = 0.43 - 0.04 * k, 0.50 - 0.045 * k       # top height / lateral half-width of the oval
        prof = [("oval", hz, hy, 0.10), ("oval", hz - t, hy - t, 0.10 - t)]
        if k == 0:
            axial(f, "section0", "x", prof, -0.5, BASE_END, S)
            axial(f, "collar0", "x", [("oval", hz + 0.012, hy + 0.012, 0.112), ("oval", hz, hy, 0.10)], BASE_END - 0.2, BASE_END, S)
        else:
            axial(f, "section%d" % k, "x", prof, "Start%d" % k, "End%d" % k, S if k <= 2 else Tg)
            axial(f, "collar%d" % k, "x", [("oval", hz + 0.012, hy + 0.012, 0.112), ("oval", hz, hy, 0.10)],
                  "Collar%d" % k, "End%d" % k, S)
    axial(f, "cable", "x", [rect(0.445, 0.47, -0.015, 0.015)], -0.4, "CableEnd", C)
    f.box("eye_l", EYE_S - 0.3, EYE_S + 0.3, -(EYE_N + 0.2), -0.43, 0.11, 0.17, S)
    f.box("eye_r", EYE_S - 0.3, EYE_S + 0.3, -(EYE_N + 0.2), -0.43, -0.17, -0.11, S)
    axial(f, "rear_cap", "x", [("oval", 0.50, 0.43, 0.10)], -0.54, -0.5, S)
    sym = load_nested(f, head_path)
    lvl = DB.FilteredElementCollector(f.doc).OfClass(DB.Level).FirstElement()
    head = f.fc.NewFamilyInstance(lvl.GetPlaneReference(), V(f.val("End6"), 0, 0), DB.XYZ.BasisX, sym)
    f.doc.Regenerate()
    lock_ref(f, head, LR, rp(f, "x", "End6"), f.plan)
    assoc(f, head, "PaintMaterial", S)
    assoc(f, head, "SheaveMaterial", R)
    f.solids["head"] = head
    return f


# ====================================================================== nested: superstructure
def superstructure_family(boom_path, cyl_path, hook_path):
    """Z up, X = boom direction, origin = slew centre at ground level (host places it on the slew line)."""
    f = nested("EZMC_Superstructure")
    S = matp(f, "PaintMaterial", "EZMC_Yellow_Paint")
    D = matp(f, "ChassisMaterial", "EZMC_Chassis_DarkGrey")
    G = matp(f, "GlassMaterial", "EZMC_Glass")
    CW = matp(f, "CounterweightMaterial", "EZMC_Counterweight_Grey")
    Rd = matp(f, "RodMaterial", "EZMC_Cylinder_Chrome")
    C = matp(f, "CableMaterial", "EZMC_Steel_Cable")
    Hk = matp(f, "HookMaterial", "EZMC_Hook")
    Hr = matp(f, "HandrailMaterial", "EZMC_Ladder_Handrail")
    Rm = matp(f, "SheaveMaterial", "EZMC_Rim_Grey")
    A = "EZMC_Light_Amber"
    g = DB.GroupTypeId.Constraints
    angle(f, "BoomAngle", 50.0)
    for k in range(1, 7):
        own(f, "Tele%dExt" % k, value=3.1, group=g)
    own(f, "HookHeight", value=8.0, group=g)
    own(f, "PivotOffset", value=2.025)
    own(f, "PivotHeight", value=3.52)
    own(f, "TailSwingRadius", value=3.77)
    own(f, "BallastTailRadius", value=4.71)
    yesno(f, "BallastFitted", 1)
    own(f, "CounterweightLength", value=0.9)
    own(f, "SuperstructureWidth", value=2.5)
    own(f, "UpperCabLength", value=1.95)
    own(f, "UpperCabFrontX", value=1.80)
    own(f, "CylBaseX", value=0.9)
    own(f, "CylBaseZ", value=2.65)
    own(f, "SuperHalfW", "SuperstructureWidth / 2")
    own(f, "SuperHalfWg", "SuperHalfW + 0.02 m")
    own(f, "SuperHalfWi", "SuperHalfW - 0.04 m")
    own(f, "CwInnerX", "TailSwingRadius - CounterweightLength")
    own(f, "BallastX", "if(BallastTailRadius < TailSwingRadius + 0.1 m, TailSwingRadius + 0.1 m, BallastTailRadius)")
    own(f, "PivotTop", "PivotHeight + 0.35 m")
    own(f, "CabGlassBack", "UpperCabLength - 0.35 m")
    own(f, "Off015", value=0.15)
    own(f, "Off003", value=0.03)
    # boom geometry (same formulas as EZMC_Boom)
    own(f, "SumExt", "Tele1Ext + Tele2Ext + Tele3Ext + Tele4Ext + Tele5Ext + Tele6Ext")
    own(f, "End6", "%.2f m + SumExt" % (START0 + 0.25 + TELE_LEN))
    own(f, "RopeS", "End6 + %.2f m" % SHEAVE_X)
    own(f, "TipDX", "RopeS * cos(BoomAngle) - %.2f m * sin(BoomAngle)" % SHEAVE_Y)
    own(f, "RopeTopZ", "PivotHeight + RopeS * sin(BoomAngle) - %.2f m * cos(BoomAngle) - 0.295 m" % (-SHEAVE_Y))
    own(f, "HookDX", "TipDX + %.3f m" % HOOK_DX)
    own(f, "HookZ", "if(HookHeight > RopeTopZ - 0.5 m, RopeTopZ - 0.5 m, if(HookHeight < 2 m, 2 m, HookHeight))")
    for nm, off in (("FallA0", 0.045), ("FallA1", 0.075), ("FallB0", 0.115), ("FallB1", 0.145)):
        own(f, nm, "TipDX %s %.3f m" % ("-" if off < 0 else "+", abs(off)))
    own(f, "LuffEyeDX", "%.2f m * cos(BoomAngle) + %.2f m * sin(BoomAngle)" % (EYE_S, EYE_N))
    own(f, "LuffEyeZ", "PivotHeight + %.2f m * sin(BoomAngle) - %.2f m * cos(BoomAngle)" % (EYE_S, EYE_N))
    own(f, "CylDX", "LuffEyeDX - PivotOffset - CylBaseX")
    own(f, "CylDZ", "LuffEyeZ - CylBaseZ")
    own(f, "CylinderLength", "sqrt(CylDX * CylDX + CylDZ * CylDZ)")
    # ---------------- planes
    pPiv = rp(f, "x", "PivotOffset", None, -1)
    pPivZ = rp(f, "z", "PivotHeight")
    pTail = rp(f, "x", "TailSwingRadius", None, -1)
    pCwIn = rp(f, "x", "CwInnerX", None, -1)
    pBal = rp(f, "x", "BallastX", None, -1)
    pSWp, pSWm = rp(f, "y", "SuperHalfW", None, 1), rp(f, "y", "SuperHalfW", None, -1)
    pSWg = rp(f, "y", "SuperHalfWg", None, 1)
    pSWim = rp(f, "y", "SuperHalfWi", None, -1)
    pCabF = rp(f, "x", "UpperCabFrontX")
    pCabR = rp(f, "x", "UpperCabLength", pCabF, -1)
    pCabG = rp(f, "x", "Off003", pCabF, 1)
    pCabGb = rp(f, "x", "CabGlassBack", pCabF, -1)
    pCabGf = rp(f, "x", "Off015", pCabF, -1)
    pTip = rp(f, "x", "HookDX", pPiv, 1)
    fa0, fa1 = rp(f, "x", "FallA0", pPiv, 1), rp(f, "x", "FallA1", pPiv, 1)
    fb0, fb1 = rp(f, "x", "FallB0", pPiv, 1), rp(f, "x", "FallB1", pPiv, 1)
    pEye = rp(f, "x", "LuffEyeDX", pPiv, 1)
    pEyeZ = rp(f, "z", "LuffEyeZ")
    pCylB = rp(f, "x", "CylBaseX")
    pCylBZ = rp(f, "z", "CylBaseZ")
    # ---------------- body
    pbox(f, "turntable", (-3.0, 1.9), (pSWm, pSWp), (2.05, 2.45), S)
    pbox(f, "machinery_house", (-2.85, 0.3), (pSWm, -0.65), (2.45, 3.2), S)
    pbox(f, "left_house", (-2.85, -1.0), (0.65, pSWp), (2.45, 3.1), S)
    pbox(f, "counterweight", (pTail, pCwIn), (pSWm, pSWp), (2.45, 2.72), CW)
    pbox(f, "counterweight_b", (pTail, pCwIn), (pSWm, pSWp), (2.735, 3.01), CW)
    own(f, "SuperHalfWo0", "SuperHalfW + 0.008 m")
    pSWo_m0, pSWo_p0 = rp(f, "y", "SuperHalfWo0", None, -1), rp(f, "y", "SuperHalfWo0", None, 1)
    xt, xi = -f.val("TailSwingRadius"), -f.val("CwInnerX")
    lprism(f, "counterweight_c", [(xt, 3.025), (xi, 3.025), (xi, 3.3), (xt + 0.15, 3.3), (xt, 3.15)], (pSWm, pSWp), CW,
           [(XN, pTail), (XP, pCwIn)])
    # red / white warning bands on both sides of the counterweight's rear corners
    Wt = matp(f, "StripeMaterial", "EZMC_Warning_White")
    Rs = matp(f, "WarningMaterial", "EZMC_Stabilizer")
    for k in range(5):
        own(f, "CwStripe%d" % k, "TailSwingRadius - %.2f m" % (0.02 + 0.07 * k))
    pst = [rp(f, "x", "CwStripe%d" % k, None, -1) for k in range(5)]
    for k in range(4):
        m_ = Rs if k % 2 == 0 else Wt
        pbox(f, "cw_stripe_l%d" % k, (pst[k], pst[k + 1]), (pSWp, pSWo_p0), (2.50, 3.10), m_)
        pbox(f, "cw_stripe_r%d" % k, (pst[k], pst[k + 1]), (pSWo_m0, pSWm), (2.50, 3.10), m_)
    bal = pbox(f, "ballast", (pBal, pTail), (-1.15, 1.15), (2.5, 3.2), CW)
    vis(f, bal, "BallastFitted")
    for s, nm in ((1, "l"), (-1, "r")):
        pbox(f, "pivot_lug_" + nm, (-2.6, -1.5), (min(s * 0.52, s * 0.60), max(s * 0.52, s * 0.60)), (2.45, "PivotTop"), S)
        pbox(f, "cyl_clevis_" + nm, (0.6, 1.2), (min(s * 0.19, s * 0.25), max(s * 0.19, s * 0.25)), (2.45, 2.85), S)
    # operator cab: raked lower nose, vertical front glass, sloped roof glass
    cF, cR = f.val("UpperCabFrontX"), f.val("UpperCabFrontX") - f.val("UpperCabLength")
    lprism(f, "upper_cab", [(cR, 2.45), (cF - 0.15, 2.45), (cF, 2.70), (cF, 3.55), (cF - 0.45, 3.95), (cR, 3.95)],
           (0.65, pSWp), S, [(XP, pCabF), (XN, pCabR)])
    pbox(f, "upper_cab_windscreen", (pCabF, pCabG), (0.72, 1.18), (2.75, 3.50), G)
    n_ = (0.40 / 0.602, 0.45 / 0.602)
    g0, g1 = (cF - 0.45 * 0.08, 3.55 + 0.40 * 0.08), (cF - 0.45 * 0.92, 3.55 + 0.40 * 0.92)
    f.prism_xz("upper_cab_roof_glass", [g0, g1, (g1[0] + 0.012 * n_[0], g1[1] + 0.012 * n_[1]),
                                        (g0[0] + 0.012 * n_[0], g0[1] + 0.012 * n_[1])], 0.72, 1.18, G)
    lprism(f, "upper_cab_side_window", [(cR + 0.35, 2.80), (cF - 0.05, 2.80), (cF - 0.05, 3.50), (cF - 0.45, 3.86),
                                        (cR + 0.35, 3.86)], (pSWp, pSWg), G)
    pbox(f, "cab_beacon", (0.9, 1.1), (0.9, 1.0), (3.95, 4.0), A)
    # operator cab: sun visor over the windscreen and a guard grille in front of it
    own(f, "Off060", value=0.06)
    own(f, "Off080", value=0.08)
    own(f, "Off120", value=0.12)
    pG0, pG1, pVis = rp(f, "x", "Off060", pCabF, 1), rp(f, "x", "Off080", pCabF, 1), rp(f, "x", "Off120", pCabF, 1)
    for i, y in enumerate([0.70, 0.94, 1.20]):
        pbox(f, "cab_guard_v%d" % i, (pG0, pG1), (y, y + 0.025), (2.78, 3.52), Hr)
    for i, z in enumerate([2.78, 3.495]):
        pbox(f, "cab_guard_h%d" % i, (pG0, pG1), (0.725, 1.20), (z, z + 0.025), Hr)
    # engine louvres on the machinery house and the left house
    own(f, "SuperHalfWo", "SuperHalfW + 0.012 m")
    pSWo_m, pSWo_p = rp(f, "y", "SuperHalfWo", None, -1), rp(f, "y", "SuperHalfWo", None, 1)
    for i, z in enumerate([2.62, 2.74, 2.86, 2.98]):
        pbox(f, "louvre_r%d" % i, (-2.4, -0.9), (pSWo_m, pSWm), (z, z + 0.05), D)
        pbox(f, "louvre_l%d" % i, (-2.6, -1.3), (pSWp, pSWo_p), (z, z + 0.05), D)
    # counterweight: stacked slab joints
    for i, z in enumerate([2.72, 3.01]):
        pbox(f, "cw_joint%d" % i, (pTail, pCwIn), (pSWm, pSWp), (z, z + 0.015), D)
    for i, x in enumerate([-2.6, -1.6, -0.6]):
        pbox(f, "rail_post%d" % i, (x, x + 0.04), (pSWm, pSWim), (3.2, 3.91), Hr)
    pbox(f, "rail_top", (-2.6, -0.56), (pSWm, pSWim), (3.91, 3.95), Hr)
    pbox(f, "rail_mid_a", (-2.56, -1.6), (pSWm, pSWim), (3.55, 3.59), Hr)
    pbox(f, "rail_mid_b", (-1.56, -0.6), (pSWm, pSWim), (3.55, 3.59), Hr)
    f.wheel("winch_flange_a", -1.8, 3.55, 0.34, -1.15, -1.10, D)
    f.wheel("winch_flange_b", -1.8, 3.55, 0.34, -0.80, -0.75, D)
    f.wheel("winch_rope", -1.8, 3.55, 0.30, -1.10, -0.80, C)
    # ---------------- rope falls
    pbox(f, "rope_fall_a", (fa0, fa1), (-0.015, 0.015), ("HookZ", "RopeTopZ"), C)
    pbox(f, "rope_fall_b", (fb0, fb1), (-0.015, 0.015), ("HookZ", "RopeTopZ"), C)
    # ---------------- luff rig: reference line from the pivot, angle = BoomAngle (Front view)
    a = f.fm.CurrentType.AsDouble(f.fm.get_Parameter("BoomAngle"))
    P0 = V(-f.val("PivotOffset"), 0, f.val("PivotHeight"))
    luff = ref_line(f, P0, P0 + V(12 * math.cos(a), 0, 12 * math.sin(a)), DB.XYZ.BasisY.Negate())
    pin(f, f.front, pPiv.GetReference(), luff, 0)
    pin(f, f.front, pPivZ.GetReference(), luff, 0)
    arc = DB.Arc.Create(P0, M(4), 0, a, DB.XYZ.BasisX, DB.XYZ.BasisZ)
    d = f.fc.NewAngularDimension(f.front, arc, pPivZ.GetReference(), lref(f, luff.UniqueId))
    d.FamilyLabel = f.fm.get_Parameter("BoomAngle")
    f.doc.Regenerate()
    bsym = load_nested(f, boom_path)
    boom = f.fc.NewFamilyInstance(sref(f, luff.UniqueId, 2), P0, luff.GeometryCurve.Direction, bsym)
    f.doc.Regenerate()
    for k in range(1, 7):
        assoc(f, boom, "Tele%dExt" % k, "Tele%dExt" % k)
    assoc(f, boom, "PaintMaterial", S)
    assoc(f, boom, "CableMaterial", C)
    assoc(f, boom, "SheaveMaterial", Rm)
    f.solids["boom"] = boom
    # ---------------- luffing cylinder rig: line from the base eye to the boom eye
    B0 = V(f.val("CylBaseX"), 0, f.val("CylBaseZ"))
    E0 = V(f.val("LuffEyeDX") - f.val("PivotOffset"), 0, f.val("LuffEyeZ"))
    cl = ref_line(f, B0, E0, DB.XYZ.BasisY.Negate())
    pin(f, f.front, pCylB.GetReference(), cl, 0)
    pin(f, f.front, pCylBZ.GetReference(), cl, 0)
    pin(f, f.front, pEye.GetReference(), cl, 1)
    pin(f, f.front, pEyeZ.GetReference(), cl, 1)
    csym = load_nested(f, cyl_path)
    cyl = f.fc.NewFamilyInstance(sref(f, cl.UniqueId, 2), B0, cl.GeometryCurve.Direction, csym)
    f.doc.Regenerate()
    assoc(f, cyl, "CylinderLength", "CylinderLength")
    assoc(f, cyl, "BarrelMaterial", S)
    assoc(f, cyl, "RodMaterial", Rd)
    f.solids["luff_cylinder"] = cyl
    # ---------------- hook block: x locked to the tip plane, elevation = HookZ
    hsym = load_nested(f, hook_path)
    lvl = DB.FilteredElementCollector(f.doc).OfClass(DB.Level).FirstElement()
    hk = f.fc.NewFamilyInstance(lvl.GetPlaneReference(), V(f.val("HookDX") - f.val("PivotOffset"), 0, 0), DB.XYZ.BasisX, hsym)
    f.doc.Regenerate()
    f.fm.AssociateElementParameterToFamilyParameter(hk.get_Parameter(DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM),
                                                    f.fm.get_Parameter("HookZ"))
    lock_ref(f, hk, LR, pTip, f.plan)
    assoc(f, hk, "PaintMaterial", S)
    assoc(f, hk, "SheaveMaterial", Rm)
    assoc(f, hk, "HookMaterial", Hk)
    f.solids["hook_block"] = hk
    return f


# ====================================================================== host
AXLES = [("1", "Axle1X", 1), ("2", "Axle2X", 1), ("3", "Axle3X", 1), ("4", "Axle4Back", -1)]


def mobile_crane3(f, defs, paths):
    identity_and_machine(f, defs, "mobile_crane", MC3)
    setup_mats(f)
    S = matp(f, "PaintMaterial", "EZMC_Yellow_Paint")
    D = matp(f, "ChassisMaterial", "EZMC_Chassis_DarkGrey")
    Ty = matp(f, "TyreMaterial", "EZMC_Tyre_Black")
    Rm = matp(f, "RimMaterial", "EZMC_Rim_Grey")
    Rd = matp(f, "CylinderRodMaterial", "EZMC_Cylinder_Chrome")
    C = matp(f, "CableMaterial", "EZMC_Steel_Cable")
    St = matp(f, "StabilizerMaterial", "EZMC_Stabilizer")
    G = matp(f, "GlassMaterial", "EZMC_Glass")
    Hr = matp(f, "LadderHandrailMaterial", "EZMC_Ladder_Handrail")
    Hk = matp(f, "HookMaterial", "EZMC_Hook")
    CW = matp(f, "CounterweightMaterial", "EZMC_Counterweight_Grey")
    Lw, La, Lr = "EZMC_Light_White", "EZMC_Light_Amber", "EZMC_Light_Red"
    g = DB.GroupTypeId.Constraints
    # ---------------- user controls (instance parameters)
    angle(f, "SlewAngle", 0.0)
    angle(f, "BoomAngle", 50.0)
    angle(f, "BoomAngleMax", 82.0, group=DB.GroupTypeId.Data)
    angle(f, "Angle0", 0.0, group=DB.GroupTypeId.Data)
    angle(f, "Angle180", 180.0, group=DB.GroupTypeId.Data)
    angle(f, "Angle360", 360.0, group=DB.GroupTypeId.Data)
    yesno(f, "UniformTelescoping", 1, group=g)
    own(f, "BoomExtension", value=18.6, group=g)
    for k in range(1, 7):
        own(f, "Tele%dExt" % k, value=3.1, group=g)
    own(f, "HookHeight", value=8.0, group=g)
    yesno(f, "OutriggersDeployed", 1, group=g)
    yesno(f, "UniformOutriggers", 1, group=g)
    own(f, "OutriggerReach", value=3.65, group=g)
    for c in ("FL", "FR", "RL", "RR"):
        own(f, "OutriggerReach" + c, value=3.65, group=g)
    own(f, "OutriggerSupportHeight", value=0.45, group=g)
    own(f, "PadSize", value=0.5)
    own(f, "PadThickness", value=0.1)
    own(f, "TyreDiameter", value=1.48)
    own(f, "TyreWidth", value=0.445)
    own(f, "TrackWidth", value=2.10)
    own(f, "CarrierWidth", value=2.55)
    own(f, "Axle3X", value=0.50)
    own(f, "AxleSpacing12", value=2.48)
    own(f, "AxleSpacing23", value=2.86)
    own(f, "AxleSpacing34", value=1.67)
    own(f, "FrontOverhang", value=2.241)
    own(f, "RearOverhang", value=2.30)
    own(f, "CarrierCabHeight", value=3.05)
    own(f, "OutriggerFrontX", value=4.729)
    own(f, "OutriggerRearBack", value=2.717)
    own(f, "PivotOffset", value=2.025)
    own(f, "PivotHeight", value=3.52)
    own(f, "TailSwingRadius", value=3.77)
    own(f, "BallastTailRadius", value=4.71)
    yesno(f, "BallastFitted", 1, group=g)
    own(f, "CounterweightLength", value=0.9)
    own(f, "SuperstructureWidth", value=2.5)
    own(f, "UpperCabLength", value=1.95)
    # ---------------- guarded / derived values
    for k in range(1, 7):
        own(f, "Tele%dExtEff" % k, "if(UniformTelescoping, if(BoomExtension > %.1f m, %.2f m, if(BoomExtension < 0 m, 0 m, BoomExtension / 6)), "
            "if(Tele%dExt > %.1f m, %.1f m, if(Tele%dExt < 0 m, 0 m, Tele%dExt)))" % (6 * TELE_MAX, TELE_MAX, k, TELE_MAX, TELE_MAX, k, k))
    angle(f, "BoomAngleEff", formula="if(BoomAngle > BoomAngleMax, BoomAngleMax, if(BoomAngle < Angle0, Angle0, BoomAngle))")
    angle(f, "SlewDim", formula="if(SlewAngle > Angle180, SlewAngle - Angle360, if(SlewAngle < Angle0 - Angle180, SlewAngle + Angle360, SlewAngle))")
    for c in ("FL", "FR", "RL", "RR"):
        own(f, "Reach%sEff" % c, "if(OutriggersDeployed, if(UniformOutriggers, if(OutriggerReach > 3.65 m, 3.65 m, if(OutriggerReach < 1.4 m, 1.4 m, OutriggerReach)), "
            "if(OutriggerReach%s > 3.65 m, 3.65 m, if(OutriggerReach%s < 1.4 m, 1.4 m, OutriggerReach%s))), %.2f m)" % (c, c, c, STOWED))
    own(f, "SupportHeightEff", "if(OutriggersDeployed, OutriggerSupportHeight, 0.05 m)")
    own(f, "SumExt", " + ".join(["Tele%dExtEff" % k for k in range(1, 7)]))
    own(f, "BoomTotalLength", "%.2f m + SumExt" % (START0 + 0.25 + TELE_LEN + HEAD_LEN), group=DB.GroupTypeId.Data)
    own(f, "TipDXh", "(BoomTotalLength - %.2f m) * cos(BoomAngleEff) + %.2f m * sin(BoomAngleEff) + %.3f m" % (HEAD_LEN - SHEAVE_X, -SHEAVE_Y, HOOK_DX))
    own(f, "HookRadius", "if(TipDXh - PivotOffset < 1 m, 1 m, TipDXh - PivotOffset)", group=DB.GroupTypeId.Data)
    own(f, "TyreR", "TyreDiameter / 2")
    own(f, "TrackHalf", "TrackWidth / 2")
    own(f, "BodyHalf", "CarrierWidth / 2")
    own(f, "BodyHalfIn", "BodyHalf - 0.12 m")
    own(f, "BodyHalfG", "BodyHalf + 0.02 m")
    own(f, "MirrorArm", "BodyHalf + 0.25 m")
    own(f, "MirrorIn", "BodyHalf + 0.20 m")
    own(f, "MirrorOut", "BodyHalf + 0.27 m")
    own(f, "BodyHalfStep", "BodyHalf - 0.25 m")
    own(f, "Axle2X", "Axle3X + AxleSpacing23")
    own(f, "Axle1X", "Axle2X + AxleSpacing12")
    own(f, "Axle4Back", "AxleSpacing34 - Axle3X")
    own(f, "Wheelbase", "AxleSpacing12 + AxleSpacing23 + AxleSpacing34", group=DB.GroupTypeId.Data)
    own(f, "CabFrontX", "Axle1X + FrontOverhang")
    own(f, "CabRearX", "Axle1X + TyreR + 0.05 m")
    own(f, "RearX", "Axle4Back + RearOverhang")
    own(f, "ChassisLength", "CabFrontX + RearX", group=DB.GroupTypeId.Data)
    own(f, "OverallLength", "if(BoomTotalLength - PivotOffset > CabFrontX + 0.12 m, BoomTotalLength - PivotOffset, CabFrontX + 0.12 m) + "
        "if(BallastFitted, BallastTailRadius, TailSwingRadius)", group=DB.GroupTypeId.Data)
    own(f, "EngineBack", "RearX - 1.3 m")
    own(f, "TailLightX", "RearX + 0.03 m")
    own(f, "CabGlassX", "CabFrontX + 0.012 m")
    own(f, "HeadlightX", "CabFrontX + 0.04 m")
    own(f, "BumperX", "CabFrontX + 0.12 m")
    own(f, "CabWinBack", "CabRearX + 0.15 m")
    own(f, "CabWinFront", "CabFrontX - 0.12 m")
    own(f, "MirrorArmX0", "CabFrontX - 0.30 m")
    own(f, "MirrorArmX1", "CabFrontX - 0.25 m")
    own(f, "MirrorX0", "CabFrontX - 0.31 m")
    own(f, "StepX1", "CabRearX + 0.6 m")
    own(f, "StepX0", "CabRearX + 0.1 m")
    own(f, "BeaconX0", "CabRearX + 0.3 m")
    own(f, "BeaconX1", "CabRearX + 0.5 m")
    own(f, "DeckBottom", "TyreDiameter + 0.04 m")
    own(f, "DeckTop", "DeckBottom + 0.28 m")
    own(f, "EngineTop", "DeckTop + 0.2 m")
    own(f, "CabGlassTop", "CarrierCabHeight - 0.12 m")
    own(f, "CabWinTop", "CarrierCabHeight - 0.15 m")
    own(f, "BeaconTop", "CarrierCabHeight + 0.12 m")
    own(f, "SlewRingTop", value=2.05)
    own(f, "AxleBot", "TyreR - 0.09 m")
    own(f, "AxleTop", "TyreR + 0.09 m")
    for n, nm, s in AXLES:
        own(f, "Axle%sA" % n, "%s - 0.09 m" % nm)
        own(f, "Axle%sB" % n, "%s + 0.09 m" % nm)
    # EZ machine parameters follow the model
    f.fm.SetFormula(f.fm.get_Parameter("EZ_BoomLength"), "BoomTotalLength")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_MaxReach"), "HookRadius")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_TailSwingRadius"), "if(BallastFitted, BallastTailRadius, TailSwingRadius)")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_MaxHeight"), "PivotHeight + BoomTotalLength * sin(BoomAngleEff) + 0.45 m")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_MachineWidth"), "CarrierWidth")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_MachineLength"), "OverallLength")
    f.fm.SetFormula(f.fm.get_Parameter("EZ_MachineHeight"), "PivotHeight + 0.48 m")
    f.doc.Regenerate()
    # ---------------- planes
    pRear = rp(f, "x", "RearX", None, -1)
    pCabR, pCabF = rp(f, "x", "CabRearX"), rp(f, "x", "CabFrontX")
    pBp, pBm = rp(f, "y", "BodyHalf", None, 1), rp(f, "y", "BodyHalf", None, -1)
    pBip, pBim = rp(f, "y", "BodyHalfIn", None, 1), rp(f, "y", "BodyHalfIn", None, -1)
    pBgp, pBgm = rp(f, "y", "BodyHalfG", None, 1), rp(f, "y", "BodyHalfG", None, -1)
    # ---------------- carrier
    pbox(f, "chassis_frame", (pRear, pCabR), (-0.55, 0.55), (0.95, "DeckBottom"), D)
    pbox(f, "deck", (pRear, pCabR), (pBm, pBp), ("DeckBottom", "DeckTop"), D)
    pbox(f, "engine_housing", (pRear, rp(f, "x", "EngineBack", None, -1)), (-0.95, 0.95), ("DeckTop", "EngineTop"), S)
    # driver cab on the left (+y) with raked windscreen and sloped roof front; lower equipment box on the right
    cF, cR, cH = f.val("CabFrontX"), f.val("CabRearX"), f.val("CarrierCabHeight")
    pCabH = rp(f, "z", "CarrierCabHeight")
    lprism(f, "carrier_cab", [(cR, 0.55), (cF, 0.55), (cF, 1.80), (cF - 0.30, 2.95), (cF - 0.42, cH), (cR, cH)],
           (-0.30, pBp), S, [(XP, pCabF), (XN, pCabR), (ZP, pCabH)])
    lprism(f, "carrier_rbox", [(cR, 0.55), (cF, 0.55), (cF, 1.80), (cF - 0.25, 2.35), (cR, 2.35)],
           (pBm, -0.30), S, [(XP, pCabF), (XN, pCabR)])
    pCabG = rp(f, "x", "CabGlassX")
    S_ = lambda t: (cF - 0.30 * t, 1.80 + 1.15 * t)
    i1 = S_((2.90 - 1.80) / 1.15)
    nv = (0.968 * 0.012, 0.2525 * 0.012)
    lprism(f, "cab_windscreen", [S_((1.85 - 1.80) / 1.15), (cF + 0.012, 1.85), (cF + 0.012, 1.87),
                                 (i1[0] + nv[0], i1[1] + nv[1]), i1], (-0.22, 1.18), G, [(XP, pCabG)])
    pWb = rp(f, "x", "CabWinBack")
    lprism(f, "cab_window_l", [(cR + 0.15, 1.90), (cF - 0.40, 1.90), (cF - 0.55, 2.85), (cR + 0.15, 2.85)],
           (pBp, pBgp), G, [(XN, pWb)])
    # engine / equipment cover behind the cab, with an air intake
    lprism(f, "front_body", [(5.00, 1.80), (cR, 1.80), (cR, 2.30), (5.15, 2.30), (5.00, 2.15)], (pBm, pBp), S, [(XP, pCabR)])
    pbox(f, "air_intake", (5.40, 6.20), (-0.90, -0.20), (2.30, 2.36), D)
    pHl = rp(f, "x", "HeadlightX")
    pbox(f, "headlight_l", (pCabF, pHl), (0.75, 1.05), (0.75, 0.9), Lw)
    pbox(f, "headlight_r", (pCabF, pHl), (-1.05, -0.75), (0.75, 0.9), Lw)
    pbox(f, "indicator_l", (pCabF, pHl), (1.08, 1.2), (0.75, 0.9), La)
    pbox(f, "indicator_r", (pCabF, pHl), (-1.2, -1.08), (0.75, 0.9), La)
    pbox(f, "bumper", (pCabF, rp(f, "x", "BumperX")), (pBim, pBip), (0.45, 0.70), D)
    pMa0, pMa1, pM0 = rp(f, "x", "MirrorArmX0"), rp(f, "x", "MirrorArmX1"), rp(f, "x", "MirrorX0")
    for s, nm in ((1, "l"), (-1, "r")):
        pA = rp(f, "y", "MirrorIn", None, s)
        pI, pO = rp(f, "y", "MirrorIn", None, s), rp(f, "y", "MirrorOut", None, s)
        pB = pBp if s > 0 else pBm
        pbox(f, "mirror_arm_" + nm, (pMa0, pMa1), (pB, pA) if s > 0 else (pA, pB), (2.30, 2.35), D)
        pbox(f, "mirror_" + nm, (pM0, pMa1), (pI, pO) if s > 0 else (pO, pI), (1.90, 2.40), D)
        pSt = rp(f, "y", "BodyHalfStep", None, s)
        for j, z in enumerate([0.28, 0.45]):
            pbox(f, "step_%s%d" % (nm, j), (rp(f, "x", "StepX0"), rp(f, "x", "StepX1")),
                 (pSt, pB) if s > 0 else (pB, pSt), (z, z + 0.05), Hr)
        # side ladder to the deck near the slew ring
        pL = rp(f, "y", "BodyHalfG", None, s)
        ys = (pB, pL) if s > 0 else (pL, pB)
        pbox(f, "ladder_rail_a_" + nm, (1.60, 1.64), ys, (0.35, "DeckTop"), Hr)
        pbox(f, "ladder_rail_b_" + nm, (1.96, 2.00), ys, (0.35, "DeckTop"), Hr)
        for j, z in enumerate([0.55, 0.85, 1.15, 1.45]):
            pbox(f, "ladder_rung_%s%d" % (nm, j), (1.64, 1.96), ys, (z, z + 0.03), Hr)
    pbox(f, "cab_beacon", (rp(f, "x", "BeaconX0"), rp(f, "x", "BeaconX1")), (0.9, 1.1), ("CarrierCabHeight", "BeaconTop"), La)
    # cab front: grille, wipers, sun visor; rear bumper; deck walkways; storage box and fuel tank
    own(f, "GrilleX", "CabFrontX + 0.02 m")
    own(f, "WiperX", "CabFrontX + 0.045 m")
    own(f, "VisorX", "CabFrontX + 0.14 m")
    own(f, "VisorZ0", "CabGlassTop + 0.02 m")
    own(f, "VisorZ1", "CabGlassTop + 0.07 m")
    own(f, "RearBumperIn", "RearX - 0.10 m")
    own(f, "WalkTop", "DeckTop + 0.012 m")
    own(f, "SideBoxX1", "if(Axle2X - TyreR - 0.07 m > 2.25 m, Axle2X - TyreR - 0.07 m, 2.25 m)")
    pbox(f, "grille", (pCabF, rp(f, "x", "GrilleX")), (-0.62, 0.62), (1.0, 1.6), D)

    pbox(f, "rear_bumper", (pRear, rp(f, "x", "RearBumperIn", None, -1)), (-1.1, 1.1), (0.45, 0.75), D)
    for s_, nm_ in ((1, "l"), (-1, "r")):
        ys_ = (1.16, pBp) if s_ > 0 else (pBm, -1.16)
        pbox(f, "walkway_" + nm_, (pRear, 4.98), ys_, ("DeckTop", "WalkTop"), Hr)
    pSb = rp(f, "x", "SideBoxX1")
    pbox(f, "storage_box_l", (2.06, pSb), (0.80, 1.255), (0.72, 1.45), S)
    pbox(f, "fuel_tank_r", (2.06, pSb), (-1.255, -0.80), (0.80, 1.40), D)
    pTl = rp(f, "x", "TailLightX", None, -1)
    pbox(f, "tail_light_l", (pTl, pRear), (0.8, 1.1), (1.55, 1.70), Lr)
    pbox(f, "tail_light_r", (pTl, pRear), (-1.1, -0.8), (1.55, 1.70), Lr)
    for n, nm, s in AXLES:
        pa = rp(f, "x", "Axle%s%s" % (n, "A" if s > 0 else "B"), None, s)
        pb = rp(f, "x", "Axle%s%s" % (n, "B" if s > 0 else "A"), None, s)
        pbox(f, "axle%s" % n, (pa, pb), (-0.80, 0.80), ("AxleBot", "AxleTop"), D)
    zcyl(f, "slewing_ring", 0, 0, 1.15, "DeckTop", "SlewRingTop", D)
    log("  build: planes+carrier done")
    # ---------------- wheels: hosted on the track planes, locked to axle planes and axle height plane
    wsym = load_nested(f, paths["wheel"])
    pTp, pTm = rp(f, "y", "TrackHalf", None, 1), rp(f, "y", "TrackHalf", None, -1)
    pAz = rp(f, "z", "TyreR")
    for n, nm, s in AXLES:
        px_ = rp(f, "x", nm, None, s)
        for side, pT in (("L", pTp), ("R", pTm)):
            w = f.fc.NewFamilyInstance(pT.GetReference(), V(s * f.val(nm), _c(pT, "y"), f.val("TyreR")), DB.XYZ.BasisX, wsym)
            f.doc.Regenerate()
            lock_ref(f, w, LR, px_, f.plan)
            lock_ref(f, w, FB, pAz, f.front)
            for a_, b_ in (("TyreDiameter", "TyreDiameter"), ("TyreWidth", "TyreWidth"), ("TyreMaterial", Ty), ("RimMaterial", Rm)):
                assoc(f, w, a_, b_)
            f.solids["wheel_%s%s" % (side, n)] = w
    log("  build: wheels done")
    # ---------------- outriggers
    osym = load_nested(f, paths["outrigger"])
    lvl = DB.FilteredElementCollector(f.doc).OfClass(DB.Level).FirstElement()
    for c, pname, s, side in (("FL", "OutriggerFrontX", 1, 1), ("FR", "OutriggerFrontX", 1, -1),
                              ("RL", "OutriggerRearBack", -1, 1), ("RR", "OutriggerRearBack", -1, -1)):
        o = f.fc.NewFamilyInstance(lvl.GetPlaneReference(), V(s * f.val(pname), 0, 0),
                                   DB.XYZ.BasisX if side > 0 else DB.XYZ.BasisX.Negate(), osym)
        f.doc.Regenerate()
        lock_ref(f, o, LR, rp(f, "x", pname, None, s), f.plan)
        for a_, b_ in (("Reach", "Reach%sEff" % c), ("PadSize", "PadSize"), ("PadThickness", "PadThickness"),
                       ("SupportHeight", "SupportHeightEff"), ("HousingMaterial", D), ("BeamMaterial", D),
                       ("RodMaterial", Rd), ("JackMaterial", St), ("PadVisible", "OutriggersDeployed")):
            assoc(f, o, a_, b_)
        f.solids["outrigger_" + c] = o
    log("  build: outriggers done")
    # ---------------- slew rig and superstructure
    a0 = math.radians(10)
    slew = ref_line(f, DB.XYZ.Zero, V(3 * math.cos(a0), 3 * math.sin(a0), 0), DB.XYZ.BasisZ)
    pin(f, f.plan, f.cLR.GetReference(), slew, 0)
    pin(f, f.plan, f.cFB.GetReference(), slew, 0)
    arc = DB.Arc.Create(DB.XYZ.Zero, M(2), 0, a0, DB.XYZ.BasisX, DB.XYZ.BasisY)
    d = f.fc.NewAngularDimension(f.plan, arc, f.cFB.GetReference(), lref(f, slew.UniqueId))
    f.fm.SetFormula(f.fm.get_Parameter("SlewDim"), None)
    f.fm.Set(f.fm.get_Parameter("SlewDim"), a0)
    d.FamilyLabel = f.fm.get_Parameter("SlewDim")
    f.fm.SetFormula(f.fm.get_Parameter("SlewDim"),
                    "if(SlewAngle > Angle180, SlewAngle - Angle360, if(SlewAngle < Angle0 - Angle180, SlewAngle + Angle360, SlewAngle))")
    f.doc.Regenerate()
    ssym = load_nested(f, paths["super"])
    sup = f.fc.NewFamilyInstance(sref(f, slew.UniqueId, 2), DB.XYZ.Zero, slew.GeometryCurve.Direction, ssym)
    f.doc.Regenerate()
    for a_, b_ in [("BoomAngle", "BoomAngleEff"), ("HookHeight", "HookHeight"), ("PivotOffset", "PivotOffset"),
                   ("PivotHeight", "PivotHeight"), ("TailSwingRadius", "TailSwingRadius"),
                   ("BallastTailRadius", "BallastTailRadius"), ("BallastFitted", "BallastFitted"),
                   ("CounterweightLength", "CounterweightLength"), ("SuperstructureWidth", "SuperstructureWidth"),
                   ("UpperCabLength", "UpperCabLength"), ("PaintMaterial", S), ("ChassisMaterial", D),
                   ("GlassMaterial", G), ("CounterweightMaterial", CW), ("RodMaterial", Rd), ("CableMaterial", C),
                   ("HookMaterial", Hk), ("HandrailMaterial", Hr), ("SheaveMaterial", Rm)] + \
            [("Tele%dExt" % k, "Tele%dExtEff" % k) for k in range(1, 7)]:
        assoc(f, sup, a_, b_)
    f.solids["superstructure"] = sup
    log("  build: superstructure placed")
    # ---------------- envelope rings (subcategory EZ_Envelope_Visual)
    f.ring("tail_disc", "EZ_TailSwingRadius", 0, "EZ_Zone_Crane", disc=True)
    f.ring("reach_ring", "EZ_MaxReach", 0.4, "EZ_Zone_Crane")
    return flex_tests()


# ====================================================================== validation
def boom_zmax(ang, ext_sum, pz=3.52):
    a = math.radians(ang)
    L = START0 + 0.25 + TELE_LEN + ext_sum + HEAD_LEN
    return pz + L * math.sin(a) + 0.42 * math.cos(a)


def hook_ztop(hook, ang, ext_sum, pz=3.52):
    a = math.radians(ang)
    rs = START0 + 0.25 + TELE_LEN + ext_sum + SHEAVE_X
    top = pz + rs * math.sin(a) + SHEAVE_Y * math.cos(a) - 0.295
    hz = top - 0.5 if hook > top - 0.5 else (2.0 if hook < 2.0 else hook)
    return round(hz - 1.05, 3)


def hook_radius(ang, ext_sum, po=2.025):
    a = math.radians(ang)
    rs = START0 + 0.25 + TELE_LEN + ext_sum + SHEAVE_X
    return rs * math.cos(a) - SHEAVE_Y * math.sin(a) + HOOK_DX - po


def flex_tests():
    E = 18.6
    R0 = hook_radius(50, E)
    t = [
        # boom elevation / telescoping
        ("BoomAngle", 30.0, "superstructure", "zmax", boom_zmax(30, E)),
        ("BoomAngle", 75.0, "superstructure", "zmax", boom_zmax(75, E)),
        ("BoomAngle", 82.0, "superstructure", "zmax", boom_zmax(82, E)),
        ("BoomAngle", 95.0, "superstructure", "zmax", boom_zmax(82, E)),
        ("BoomExtension", 48.6, "superstructure", "zmax", boom_zmax(50, 48.6)),
        ("BoomExtension", 0.0, "mat:EZMC_Hook", "zmax", hook_ztop(8.0, 50, 0.0)),
        ("BoomExtension", 60.0, "superstructure", "zmax", boom_zmax(50, 48.6)),
        ("UniformTelescoping", 0, "superstructure", "zmax", boom_zmax(50, E)),
        ("Tele3Ext", 8.1, "superstructure", "zmax", boom_zmax(50, E)),
        # hook
        ("HookHeight", 12.0, "mat:EZMC_Hook", "zmax", hook_ztop(12.0, 50, E)),
        ("HookHeight", 40.0, "mat:EZMC_Hook", "zmax", hook_ztop(40.0, 50, E)),
        ("HookHeight", 0.5, "mat:EZMC_Hook", "zmax", hook_ztop(0.5, 50, E)),
        ("HookHeight", 12.0, "mat:EZMC_Hook", "xcen", R0),
        # slewing
        ("SlewAngle", 90.0, "mat:EZMC_Hook", "ycen", R0),
        ("SlewAngle", 90.0, "mat:EZMC_Hook", "xcen", 0.0),
        ("SlewAngle", 180.0, "mat:EZMC_Hook", "xcen", -R0),
        ("SlewAngle", 270.0, "mat:EZMC_Hook", "ycen", -R0),
        ("SlewAngle", -45.0, "mat:EZMC_Hook", "ycen", -R0 * math.sqrt(0.5)),
        ("SlewAngle", 137.0, "wheel_L1", "xmin", 5.84 - 0.74),
        ("SlewAngle", 137.0, "outrigger_FL", "ymax", 3.65 + 0.25),
        ("SlewAngle", 180.0, "superstructure", "xmax", 4.71),
        ("BoomExtension", 40.0, "wheel_R4", "xmin", -1.17 - 0.74),
        ("BoomAngle", 10.0, "wheel_R4", "zmax", 1.48),
        # counterweight / ballast
        ("BallastFitted", 0, "superstructure", "xmin", -3.77),
        ("BallastTailRadius", 5.2, "superstructure", "xmin", -5.2),
        ("BallastFitted", 0, "mat:EZMC_Counterweight_Grey", "xmin", -3.77),
        # carrier
        ("AxleSpacing12", 2.6, "wheel_L1", "xmin", 0.5 + 2.86 + 2.6 - 0.74),
        ("AxleSpacing34", 1.9, "wheel_R4", "xmin", 0.5 - 1.9 - 0.74),
        ("Axle3X", 0.7, "wheel_L3", "xmin", 0.7 - 0.74),
        ("TyreDiameter", 1.40, "wheel_L2", "zmax", 1.40),
        ("TyreDiameter", 1.40, "deck", "zmax", 1.40 + 0.04 + 0.28),
        ("TyreWidth", 0.5, "wheel_L2", "ymax", 1.05 + 0.25 + 0.025),
        ("TrackWidth", 2.2, "wheel_L2", "ymax", 1.10 + 0.2225 + 0.025),
        ("CarrierWidth", 2.7, "deck", "ymax", 1.35),
        ("CarrierCabHeight", 3.2, "carrier_cab", "zmax", 3.2),
        ("FrontOverhang", 2.5, "carrier_cab", "xmax", 0.5 + 2.86 + 2.48 + 2.5),
        ("RearOverhang", 2.5, "deck", "xmin", -(1.67 - 0.5 + 2.5)),
        # outriggers
        ("OutriggerReach", 2.8, "outrigger_FL", "ymax", 2.8 + 0.25),
        ("OutriggerReach", 2.8, "outrigger_RR", "ymin", -(2.8 + 0.25)),
        ("OutriggerReach", 9.0, "outrigger_FR", "ymin", -(3.65 + 0.25)),
        ("UniformOutriggers", 0, "outrigger_RR", "ymin", -(3.65 + 0.25)),
        ("OutriggerReachRR", 2.4, "outrigger_RR", "ymin", -(3.65 + 0.25)),
        ("OutriggersDeployed", 0, "outrigger_FL", "ymax", STOWED + 0.13),
        ("OutriggersDeployed", 0, "outrigger_RR", "ymin", -(STOWED + 0.13)),
        ("OutriggersDeployed", 0, "outrigger_FL", "zmin", 0.55 - 0.05),
        ("OutriggerSupportHeight", 0.30, "outrigger_RL", "zmin", 0.55 - 0.30 - 0.10),
        ("PadSize", 0.7, "outrigger_FL", "ymax", 3.65 + 0.35),
        ("OutriggerFrontX", 4.5, "outrigger_FL", "xmax", 4.5 + 0.25),
        # superstructure geometry
        ("TailSwingRadius", 4.0, "mat:EZMC_Counterweight_Grey", "xmin", -4.71),
        ("PivotHeight", 3.8, "superstructure", "zmax", boom_zmax(50, E, 3.8)),
        ("PivotOffset", 2.4, "mat:EZMC_Hook", "xcen", hook_radius(50, E, 2.4)),
        ("SuperstructureWidth", 2.7, "mat:EZMC_Counterweight_Grey", "ymax", 1.35),
        # envelopes / EZ
        ("BoomAngle", 30.0, "reach_ring", "xmax", hook_radius(30, E)),
        ("BallastFitted", 0, "tail_disc", "xmax", 3.77),
    ]
    return t


def multi_tests():
    """Combined parameter states: (name, {param: value}, [(label, what, expected)])."""
    return [
        ("transport", {"BoomAngle": 0.0, "BoomExtension": 0.0, "OutriggersDeployed": 0, "BallastFitted": 0, "HookHeight": 2.0},
         [("superstructure", "zmax", 4.0), ("mat:EZMC_Hook", "xcen", hook_radius(0, 0)), ("superstructure", "xmin", -3.77),
          ("outrigger_FL", "ymax", STOWED + 0.13), ("outrigger_RL", "ymax", STOWED + 0.13), ("deck", "ymax", 1.275)]),
        ("full_reach_side", {"SlewAngle": 90.0, "BoomAngle": 30.0, "BoomExtension": 48.6, "HookHeight": 5.0},
         [("mat:EZMC_Hook", "ycen", hook_radius(30, 48.6)), ("mat:EZMC_Hook", "zmax", hook_ztop(5.0, 30, 48.6)),
          ("wheel_L1", "xmin", 5.84 - 0.74)]),
        ("steep_rear", {"SlewAngle": 200.0, "BoomAngle": 80.0, "BoomExtension": 30.0, "HookHeight": 25.0},
         [("superstructure", "zmax", boom_zmax(80, 30.0)),
          ("mat:EZMC_Hook", "xcen", -hook_radius(80, 30.0) * math.cos(math.radians(20)))]),
        ("asym_outriggers", {"UniformOutriggers": 0, "OutriggerReachFL": 3.65, "OutriggerReachFR": 2.4,
                             "OutriggerReachRL": 1.4, "OutriggerReachRR": 3.0},
         [("outrigger_FL", "ymax", 3.9), ("outrigger_FR", "ymin", -2.65), ("outrigger_RL", "ymax", 1.65),
          ("outrigger_RR", "ymin", -3.25)]),
        ("individual_telescopes", {"UniformTelescoping": 0, "Tele1Ext": 8.1, "Tele2Ext": 8.1, "Tele3Ext": 0.0,
                                   "Tele4Ext": 0.0, "Tele5Ext": 0.0, "Tele6Ext": 0.0, "BoomAngle": 60.0},
         [("superstructure", "zmax", boom_zmax(60, 16.2))]),
    ]


def _collect(f, elem, T, out, label):
    opt = DB.Options()
    opt.DetailLevel = DB.ViewDetailLevel.Fine
    geo = elem.get_Geometry(opt)
    if geo is None:
        return

    def walk(ge, tr, lab=label):
        for g in ge:
            if isinstance(g, DB.GeometryInstance):
                sub = lab
                try:
                    sym = f.doc.GetElement(g.GetSymbolGeometryId().SymbolId)
                    if sym is not None and lab != label + "/" + sym.FamilyName:
                        sub = lab + "/" + sym.FamilyName
                except Exception:
                    pass
                walk(g.GetSymbolGeometry(), tr.Multiply(g.Transform), sub)
            elif isinstance(g, DB.Solid) and g.Volume > 1e-9:
                mid = None
                for fc in g.Faces:
                    mid = fc.MaterialElementId
                    break
                m = f.doc.GetElement(mid) if mid is not None else None
                st = DB.SolidUtils.CreateTransformed(g, tr)
                try:
                    c = st.ComputeCentroid()
                    tag = "%s@(%.2f,%.2f,%.2f)" % (lab, toM(c.X), toM(c.Y), toM(c.Z))
                except Exception:
                    tag = lab
                out.append((tag, m.Name if m is not None else "<none>", st))
    walk(geo, T, label)


def all_solids(f):
    out = []
    for e in DB.FilteredElementCollector(f.doc).OfClass(DB.GenericForm).ToElements():
        if e.Subcategory is not None and e.Subcategory.Name == "EZ_Envelope_Visual":
            continue
        vp = e.get_Parameter(DB.BuiltInParameter.IS_VISIBLE_PARAM)
        if vp is not None and vp.AsInteger() == 0:
            continue
        lab = [k for k, v in f.solids.items() if v.Id == e.Id]
        _collect(f, e, DB.Transform.Identity, out, lab[0] if lab else str(e.Id.IntegerValue))
    for e in DB.FilteredElementCollector(f.doc).OfClass(DB.FamilyInstance).ToElements():
        lab = [k for k, v in f.solids.items() if v.Id == e.Id]
        _collect(f, e, DB.Transform.Identity, out, lab[0] if lab else str(e.Id.IntegerValue))
    return out


def _measure3(self, label, what):
    if label.startswith("mat:"):
        mat = label[4:]
        sol = [s for (l, m, s) in all_solids(self) if m == mat]
        xs, ys, zs = [], [], []
        for s in sol:
            for e in s.Edges:
                for p in e.Tessellate():
                    xs.append(p.X); ys.append(p.Y); zs.append(p.Z)
        if not xs:
            return float("nan")
        d = {"xmin": min(xs), "xmax": max(xs), "ymin": min(ys), "ymax": max(ys), "zmin": min(zs), "zmax": max(zs),
             "xcen": (min(xs) + max(xs)) / 2, "ycen": (min(ys) + max(ys)) / 2}
        return toM(d[what])
    if what in ("xcen", "ycen"):
        bb = self.solids[label].get_BoundingBox(None)
        return toM((bb.Min.X + bb.Max.X) / 2) if what == "xcen" else toM((bb.Min.Y + bb.Max.Y) / 2)
    if what in ("zmax", "zmin", "xmin", "xmax", "ymin", "ymax") and isinstance(self.solids[label], DB.FamilyInstance):
        xs, ys, zs = [], [], []
        for (l, m, s) in all_solids_of(self, label):
            for e in s.Edges:
                for p in e.Tessellate():
                    xs.append(p.X); ys.append(p.Y); zs.append(p.Z)
        d = {"xmin": min(xs), "xmax": max(xs), "ymin": min(ys), "ymax": max(ys), "zmin": min(zs), "zmax": max(zs)}
        return toM(d[what])
    return _measure(self, label, what)


def all_solids_of(f, label):
    out = []
    _collect(f, f.solids[label], DB.Transform.Identity, out, label)
    return out


Fam.measure = _measure3


def clash_check(f, tol=2e-5):
    """Pairwise solid intersections (m3) between all visible solids, incl. nested geometry."""
    sol = all_solids(f)
    boxes = []
    for (l, m, s) in sol:
        xs, ys, zs = [], [], []
        for e in s.Edges:
            for p in e.Tessellate():
                xs.append(p.X); ys.append(p.Y); zs.append(p.Z)
        boxes.append((min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    hits = []
    tolf = tol / 0.0283168
    for i in range(len(sol)):
        for j in range(i + 1, len(sol)):
            a, b = boxes[i], boxes[j]
            if a[1] < b[0] or b[1] < a[0] or a[3] < b[2] or b[3] < a[2] or a[5] < b[4] or b[5] < a[4]:
                continue
            try:
                x = DB.BooleanOperationsUtils.ExecuteBooleanOperation(sol[i][2], sol[j][2], DB.BooleanOperationsType.Intersect)
                v = x.Volume if x is not None else 0.0
            except Exception as e:
                v = -1.0
            if v > tolf or v < 0:
                hits.append("%s(%s) x %s(%s): %s" % (sol[i][0], sol[i][1], sol[j][0], sol[j][1],
                                                    "boolean failed" if v < 0 else "%.5f m3" % (v * 0.0283168)))
    return len(sol), hits


def material_check(f):
    bad = [(l, m) for (l, m, s) in all_solids(f) if m == "<none>" or not m.startswith(("EZMC_", "EZ_"))]
    return bad


def _finish3(self, flex, multi):
    """Flex tests with Revit error capture, combined states, clash checks per state, then save."""
    self.doc.Regenerate()
    self.t.Commit()
    bad = 0
    total = 0
    for pname, newval, label, what, expect in flex:
        total += 1
        g = DB.TransactionGroup(self.doc, "flex")
        g.Start()
        before = self.measure(label, what)
        t = DB.Transaction(self.doc, "flex value")
        c = _Catch()
        fo = t.GetFailureHandlingOptions()
        fo.SetFailuresPreprocessor(c)
        fo.SetForcedModalHandling(False)
        fo.SetClearAfterRollback(True)
        t.SetFailureHandlingOptions(fo)
        t.Start()
        try:
            p = self.fm.get_Parameter(pname)
            if p.Definition.GetDataType() == DB.SpecTypeId.Angle:
                self.fm.Set(p, math.radians(newval))
            else:
                self.set(pname, newval)
            st = t.Commit()
        except Exception as e:
            c.msgs.append("EXC " + str(e)[:120])
            if t.GetStatus() == DB.TransactionStatus.Started:
                t.RollBack()
            st = None
        try:
            after = self.measure(label, what)
        except Exception as e:
            after = float("nan")
        g.RollBack()
        ok = (st == DB.TransactionStatus.Committed and not c.msgs and after == after and abs(after - expect) < 0.02)
        bad += 0 if ok else 1
        log("  flex %s -> %s : %s %s %s -> %s (expected %.3f) %s%s" % (
            pname, newval, label, what, before, after, expect, "OK" if ok else "FAIL",
            "" if not c.msgs else "  REVIT: " + " | ".join(c.msgs)))
    for name, vals, checks in multi:
        g = DB.TransactionGroup(self.doc, "multi")
        g.Start()
        t = DB.Transaction(self.doc, "multi values")
        c = _Catch()
        fo = t.GetFailureHandlingOptions()
        fo.SetFailuresPreprocessor(c)
        fo.SetForcedModalHandling(False)
        fo.SetClearAfterRollback(True)
        t.SetFailureHandlingOptions(fo)
        t.Start()
        try:
            for pname, v in vals.items():
                p = self.fm.get_Parameter(pname)
                if p.Definition.GetDataType() == DB.SpecTypeId.Angle:
                    self.fm.Set(p, math.radians(v))
                else:
                    self.set(pname, v)
            st = t.Commit()
        except Exception as e:
            c.msgs.append("EXC " + str(e)[:120])
            if t.GetStatus() == DB.TransactionStatus.Started:
                t.RollBack()
            st = None
        for label, what, expect in checks:
            total += 1
            try:
                after = self.measure(label, what)
            except Exception:
                after = float("nan")
            ok = (st == DB.TransactionStatus.Committed and not c.msgs and after == after and abs(after - expect) < 0.02)
            bad += 0 if ok else 1
            log("  state %s: %s %s = %s (expected %.3f) %s%s" % (name, label, what, after, expect, "OK" if ok else "FAIL",
                                                               "" if not c.msgs else "  REVIT: " + " | ".join(c.msgs)))
        n, hits = clash_check(self)
        log("  state %s: clash check over %d solids: %d intersections%s" % (name, n, len(hits), "" if not hits else ": " + "; ".join(hits[:12])))
        g.RollBack()
    n, hits = clash_check(self)
    log("  default state: clash check over %d solids: %d intersections%s" % (n, len(hits), "" if not hits else ": " + "; ".join(hits[:20])))
    mb = material_check(self)
    log("  material check: %d solids without an EZMC/EZ material %s" % (len(mb), mb[:10]))
    log("  flex summary: %d checks, %d failures" % (total, bad))
    path = os.path.join(OUT, self.name + ".rfa")
    so = DB.SaveAsOptions()
    so.OverwriteExistingFile = True
    so.MaximumBackups = 1
    self.doc.SaveAs(path, so)
    self.doc.Close(False)
    CURRENT[0] = None
    log("saved", path, "elements:", len(self.solids), "failures:", bad)
    return path


def _quiet(t):
    """No modal Revit dialogs: errors are recorded and the transaction rolls back."""
    c = _Catch()
    fo = t.GetFailureHandlingOptions()
    fo.SetFailuresPreprocessor(c)
    fo.SetForcedModalHandling(False)
    fo.SetClearAfterRollback(True)
    t.SetFailureHandlingOptions(fo)
    QUIET.append(c)


QUIET = []


def build_nested_mc():
    del LOG[:]
    paths = {}
    order = [("wheel", wheel_family, None), ("jack", jack_family, None), ("outrigger", outrigger_family, "jack"),
             ("head", boom_head_family, None), ("hook", hook_block_family, None), ("cyl", luff_cylinder_family, None)]
    for key, fn, dep in order:
        try:
            paths[key] = save_nested(fn(paths[dep]) if dep else fn())
        except Exception as e:
            import traceback
            log("FAILED nested", key, e, traceback.format_exc()[-900:])
            _cleanup()
            return LOG
    try:
        paths["boom"] = save_nested(boom_family(paths["head"]))
        paths["super"] = save_nested(superstructure_family(paths["boom"], paths["cyl"], paths["hook"]))
    except Exception as e:
        import traceback
        log("FAILED nested boom/super", e, traceback.format_exc()[-1200:])
        _cleanup()
    return LOG


def nested_paths():
    n = lambda s: os.path.join(NESTED, s + ".rfa")
    return {"wheel": n("EZMC_Wheel"), "jack": n("EZMC_Jack"), "outrigger": n("EZMC_Outrigger"), "head": n("EZMC_BoomHead"),
            "hook": n("EZMC_HookBlock"), "cyl": n("EZMC_LuffCylinder"), "boom": n("EZMC_Boom"),
            "super": n("EZMC_Superstructure")}


def build_mobile_crane(load_into=None, name="EZ_MobileCrane"):
    del LOG[:]
    try:
        defs = shared_defs()
        f = Fam(name)
        _quiet(f.t)
        flex = mobile_crane3(f, defs, nested_paths())
        path = _finish3(f, flex, multi_tests())
    except Exception as e:
        import traceback
        log("FAILED", name, e, traceback.format_exc()[-1500:])
        for c in QUIET:
            log("REVIT:", " | ".join(c.msgs[:10]))
        _cleanup()
        return LOG
    if load_into is not None:
        t = DB.Transaction(load_into, "Load %s v3" % name)
        t.Start()
        ok = load_into.LoadFamily(path, _LoadOpts())
        t.Commit()
        log("loaded", os.path.basename(path), bool(ok))
    return LOG
