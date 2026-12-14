# -*- coding: utf-8 -*-
"""Mobile crane product copy + OBJ export of parameter states (run inside Revit, IronPython).

make_product(): copies EZ_MobileCrane.rfa to 06_product/MobileCrane_Revit_Family/family/Parametric_Mobile_Crane.rfa
                with brand-free identity values.
export_states(): writes one OBJ per configuration (metres, Z up), geometry read from the family document itself
                 (forms + nested family instances), envelope rings and hidden parts left out.
"""
import os
from Autodesk.Revit import DB

app = __revit__.Application
ROOT = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027"
SRC = os.path.join(ROOT, r"04_scenes\revit\families\EZ_MobileCrane.rfa")
PD = os.path.join(ROOT, r"06_product\MobileCrane_Revit_Family")
FAMDIR = os.path.join(PD, "family")
PRODUCT = os.path.join(FAMDIR, "Parametric_Mobile_Crane.rfa")
OBJ = os.path.join(PD, "obj")
F = 0.3048
LOD = 0.9

GENERIC = {"EZ_MakeModel": "Generic 4-axle all-terrain mobile crane, 90 t class, 6-section telescopic boom",
           "EZ_SourceRef": ""}

STATES = [
    ("default", {}),
    ("retracted", {"BoomAngle": 0.0, "BoomExtension": 0.0, "OutriggersDeployed": 0, "BallastFitted": 0, "HookHeight": 2.0}),
    ("extended", {"BoomAngle": 35.0, "BoomExtension": 48.6, "HookHeight": 6.0}),
    ("elevated", {"BoomAngle": 78.0, "BoomExtension": 24.0, "HookHeight": 20.0, "SlewAngle": 30.0}),
    ("outriggers_deployed", {"BoomAngle": 0.0, "BoomExtension": 0.0, "HookHeight": 2.0, "OutriggersDeployed": 1}),
    ("outriggers_stowed", {"BoomAngle": 0.0, "BoomExtension": 0.0, "HookHeight": 2.0, "OutriggersDeployed": 0}),
    ("slewed_side", {"SlewAngle": 90.0, "BoomAngle": 45.0, "BoomExtension": 18.6}),
    ("reference_pose", {"BoomAngle": 40.0, "BoomExtension": 12.0, "HookHeight": 9.0}),
]


def M(m):
    return DB.UnitUtils.ConvertToInternalUnits(float(m), DB.UnitTypeId.Meters)


def make_product():
    if not os.path.isdir(FAMDIR):
        os.makedirs(FAMDIR)
    d = app.OpenDocumentFile(SRC)
    fm = d.FamilyManager
    t = DB.Transaction(d, "brand-free identity")
    t.Start()
    for k, v in GENERIC.items():
        p = fm.get_Parameter(k)
        if p is not None:
            fm.Set(p, v)
    t.Commit()
    o = DB.SaveAsOptions()
    o.OverwriteExistingFile = True
    d.SaveAs(PRODUCT, o)
    vals = {}
    for k in GENERIC:
        p = fm.get_Parameter(k)
        vals[k] = fm.CurrentType.AsString(p)
    d.Close(False)
    return PRODUCT, vals


def _solids(doc, elem, out):
    opt = DB.Options()
    opt.DetailLevel = DB.ViewDetailLevel.Fine

    def walk(ge, tr):
        for g in ge:
            if isinstance(g, DB.GeometryInstance):
                walk(g.GetSymbolGeometry(), tr.Multiply(g.Transform))
            elif isinstance(g, DB.Solid) and g.Volume > 1e-9:
                out.append(DB.SolidUtils.CreateTransformed(g, tr))
    geo = elem.get_Geometry(opt)
    if geo is not None:
        walk(geo, DB.Transform.Identity)


def scene_solids(doc):
    sol = []
    for e in DB.FilteredElementCollector(doc).OfClass(DB.GenericForm).ToElements():
        if e.Subcategory is not None and e.Subcategory.Name == "EZ_Envelope_Visual":
            continue
        vp = e.get_Parameter(DB.BuiltInParameter.IS_VISIBLE_PARAM)
        if vp is not None and vp.AsInteger() == 0:
            continue
        _solids(doc, e, sol)
    for e in DB.FilteredElementCollector(doc).OfClass(DB.FamilyInstance).ToElements():
        _solids(doc, e, sol)
    return sol


def write_obj(doc, name):
    groups = {}
    for s in scene_solids(doc):
        for fc in s.Faces:
            mat = doc.GetElement(fc.MaterialElementId)
            mname = mat.Name if mat is not None else "Default"
            mesh = fc.Triangulate(LOD)
            lst = groups.setdefault(mname, [])
            for i in range(mesh.NumTriangles):
                tri = mesh.get_Triangle(i)
                lst.append([tri.get_Vertex(k) for k in range(3)])
    if not os.path.isdir(OBJ):
        os.makedirs(OBJ)
    lines = ["# mobile crane, metres, Z up", "mtllib materials.mtl"]
    vi, ntri = 1, 0
    for mname in sorted(groups):
        lines.append("o %s" % mname)
        lines.append("usemtl %s" % mname)
        for tri in groups[mname]:
            for p in tri:
                lines.append("v %.4f %.4f %.4f" % (p.X * F, p.Y * F, p.Z * F))
            lines.append("f %d %d %d" % (vi, vi + 1, vi + 2))
            vi += 3
            ntri += 1
    with open(os.path.join(OBJ, name + ".obj"), "w") as fh:
        fh.write("\n".join(lines))
    mtl = []
    for m in DB.FilteredElementCollector(doc).OfClass(DB.Material):
        c = m.Color
        if c is None or not c.IsValid:
            continue
        mtl += ["newmtl %s" % m.Name, "Kd %.3f %.3f %.3f" % (c.Red / 255.0, c.Green / 255.0, c.Blue / 255.0),
                "d %.2f" % (1 - m.Transparency / 100.0), ""]
    with open(os.path.join(OBJ, "materials.mtl"), "w") as fh:
        fh.write("\n".join(mtl))
    return ntri


def _set(doc, fm, k, v):
    p = fm.get_Parameter(k)
    dt = p.Definition.GetDataType()
    if p.StorageType == DB.StorageType.Integer:
        fm.Set(p, int(v))
    elif dt == DB.SpecTypeId.Angle:
        fm.Set(p, float(v) * 3.141592653589793 / 180.0)
    else:
        fm.Set(p, M(v))


def export_states(path=PRODUCT, states=STATES):
    ds = [x for x in app.Documents if x.PathName.lower() == path.lower()]
    d = ds[0] if ds else app.OpenDocumentFile(path)
    fm = d.FamilyManager
    out = []
    try:
        for name, vals in states:
            g = DB.TransactionGroup(d, "state")
            g.Start()
            try:
                t = DB.Transaction(d, "set")
                t.Start()
                for k, v in vals.items():
                    _set(d, fm, k, v)
                t.Commit()
                d.Regenerate()
                out.append((name, write_obj(d, name)))
            except Exception as e:
                import traceback
                out.append((name, "ERROR %s %s" % (e, traceback.format_exc()[-600:])))
                if t.GetStatus() == DB.TransactionStatus.Started:
                    t.RollBack()
            g.RollBack()
    finally:
        d.Close(False)
    return out
