# -*- coding: utf-8 -*-
"""Export the mobile crane family as one OBJ object per solid, tagged with its nesting path (run inside Revit).
Used for the assembly video. Writes obj/assembly_parts.obj + assembly_parts.json (path, material, bbox, centroid)."""
import os, json
from Autodesk.Revit import DB

app = __revit__.Application
ROOT = r"D:\BIM TWIN RESEARCH\PAPER_LLM_EXCLUSION_ZONES_AutCon2027"
PD = os.path.join(ROOT, r"06_product\MobileCrane_Revit_Family")
PRODUCT = os.path.join(PD, r"family\Parametric_Mobile_Crane.rfa")
OBJ = os.path.join(PD, "obj")
F = 0.3048
LOD = 0.9
POSE = {"BoomAngle": 40.0, "BoomExtension": 12.0, "HookHeight": 9.0}


def M(m):
    return DB.UnitUtils.ConvertToInternalUnits(float(m), DB.UnitTypeId.Meters)


def _set(fm, k, v):
    p = fm.get_Parameter(k)
    if p.StorageType == DB.StorageType.Integer:
        fm.Set(p, int(v))
    elif p.Definition.GetDataType() == DB.SpecTypeId.Angle:
        fm.Set(p, float(v) * 3.141592653589793 / 180.0)
    else:
        fm.Set(p, M(v))


def collect(doc):
    opt = DB.Options()
    opt.DetailLevel = DB.ViewDetailLevel.Fine
    out = []

    def walk(ge, tr, path):
        for g in ge:
            if isinstance(g, DB.GeometryInstance):
                nm = "inst"
                try:
                    sym = doc.GetElement(g.GetSymbolGeometryId().SymbolId)
                    if sym is not None:
                        nm = sym.FamilyName
                except Exception:
                    pass
                walk(g.GetSymbolGeometry(), tr.Multiply(g.Transform), path + "/" + nm)
            elif isinstance(g, DB.Solid) and g.Volume > 1e-9:
                out.append((path, DB.SolidUtils.CreateTransformed(g, tr)))

    for e in DB.FilteredElementCollector(doc).OfClass(DB.GenericForm).ToElements():
        if e.Subcategory is not None and e.Subcategory.Name == "EZ_Envelope_Visual":
            continue
        vp = e.get_Parameter(DB.BuiltInParameter.IS_VISIBLE_PARAM)
        if vp is not None and vp.AsInteger() == 0:
            continue
        geo = e.get_Geometry(opt)
        if geo is not None:
            walk(geo, DB.Transform.Identity, "host:%d" % e.Id.IntegerValue)
    for e in DB.FilteredElementCollector(doc).OfClass(DB.FamilyInstance).ToElements():
        geo = e.get_Geometry(opt)
        if geo is not None:
            walk(geo, DB.Transform.Identity, "inst:%d" % e.Id.IntegerValue)
    return out


def run():
    ds = [x for x in app.Documents if x.PathName.lower() == PRODUCT.lower()]
    d = ds[0] if ds else app.OpenDocumentFile(PRODUCT)
    fm = d.FamilyManager
    g = DB.TransactionGroup(d, "pose")
    g.Start()
    t = DB.Transaction(d, "set")
    t.Start()
    for k, v in POSE.items():
        _set(fm, k, v)
    t.Commit()
    try:
        return _write(d)
    finally:
        if g.GetStatus() == DB.TransactionStatus.Started:
            g.RollBack()
        d.Close(False)


def _write(d):
    sol = collect(d)
    lines = ["# mobile crane parts, metres, Z up", "mtllib materials.mtl"]
    meta = []
    vi = 1
    for i, (path, s) in enumerate(sol):
        mats = {}
        pts = []
        lines.append("o P%03d" % i)
        for fc in s.Faces:
            m = d.GetElement(fc.MaterialElementId)
            mn = m.Name if m is not None else "Default"
            mesh = fc.Triangulate(LOD)
            lines.append("usemtl %s" % mn)
            mats[mn] = mats.get(mn, 0) + fc.Area
            for k in range(mesh.NumTriangles):
                tri = mesh.get_Triangle(k)
                for j in range(3):
                    p = tri.get_Vertex(j)
                    lines.append("v %.4f %.4f %.4f" % (p.X * F, p.Y * F, p.Z * F))
                    pts.append((p.X * F, p.Y * F, p.Z * F))
                lines.append("f %d %d %d" % (vi, vi + 1, vi + 2))
                vi += 3
        if not pts:
            continue
        c = s.ComputeCentroid()
        main = max(mats, key=lambda k: mats[k])
        meta.append({"o": "P%03d" % i, "path": path, "mat": main, "mats": sorted(mats),
                     "vol": round(s.Volume * F ** 3, 5),
                     "c": [round(c.X * F, 3), round(c.Y * F, 3), round(c.Z * F, 3)],
                     "min": [round(min(p[a] for p in pts), 3) for a in range(3)],
                     "max": [round(max(p[a] for p in pts), 3) for a in range(3)]})
    if not os.path.isdir(OBJ):
        os.makedirs(OBJ)
    with open(os.path.join(OBJ, "assembly_parts.obj"), "w") as fh:
        fh.write("\n".join(lines))
    with open(os.path.join(OBJ, "assembly_parts.json"), "w") as fh:
        json.dump(meta, fh, indent=0)
    return len(meta)


RESULT = run()
