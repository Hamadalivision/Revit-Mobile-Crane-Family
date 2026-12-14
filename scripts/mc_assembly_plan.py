"""Builds assembly_plan.json: build steps, the parts in each step, and the sub-assemblies (units) that fly in together.
Input: assembly_parts.json written by mc_parts_export.py (one entry per Revit solid, in Revit build order)."""
import json, re, sys
src, dst = sys.argv[1], sys.argv[2]
parts = json.load(open(src))
idx = {p["o"]: int(p["o"][1:]) for p in parts}
P = lambda *r: ["P%03d" % i for a, b in r for i in range(a, b + 1)]

STEPS = [
    ("Chassis frame, axles and bumpers", "Main frame, 4 axle beams, rear bumper and tail lights",
     [P((0, 0), (36, 36), (43, 46), (41, 42))]),
    ("Wheels and tyres", "8 x EZMC_Wheel nested family: tyre, rim, disc, hub and 16 wheel nuts each", "wheels"),
    ("Deck, walkways and slewing ring", "Chassis deck, rear cover, side walkways and slewing ring",
     [P((1, 1)), P((2, 2)), P((37, 38)), P((47, 47))]),
    ("Carrier cab and front body", "Shaped cab, sloped windscreen, front body, grille, bumper, mirrors and lights",
     [P((7, 7)), P((8, 8)), P((3, 3)), P((4, 4)), P((5, 5)), P((6, 6)), P((35, 35)), P((13, 13)),
      P((9, 12)), P((14, 15)), P((24, 25)), P((16, 17)), P((26, 27)), P((34, 34))]),
    ("Ladders, storage box and fuel tank", "Access ladders on both sides, storage box and fuel tank",
     [P((18, 23)), P((28, 33)), P((39, 39)), P((40, 40))]),
    ("Outriggers and jacks", "4 x EZMC_Outrigger with nested EZMC_Jack: beam, striped jack and square pad", "outriggers"),
    ("Turntable and machinery house", "Turntable, machinery house, louvres, boom foot, railing and winch",
     [P((338, 338)), P((339, 339)), P((340, 340)), P((353, 356)), P((367, 374)), P((377, 382)), P((383, 385))]),
    ("Counterweight", "Counterweight slabs stacked bottom to top, ballast and warning bands",
     [P((341, 341)), P((375, 375)), P((342, 342)), P((376, 376)), P((343, 343)), P((352, 352)), P((344, 351))]),
    ("Operator cab", "Angled operator cab with front, roof and side glass and guard bars", [P((357, 366))]),
    ("Boom base section", "Oval base section, rear cap and luffing cylinder eye lugs", [P((320, 321), (335, 337))]),
    ("Telescopic sections 1 to 6", "6 hollow oval telescopes, each with its collar, inserted in order",
     [P((322, 323)), P((324, 325)), P((326, 327)), P((328, 329)), P((330, 331)), P((332, 333))]),
    ("Luffing cylinder", "Barrel, chrome rod and eyes; length follows the boom angle", [P((299, 302))]),
    ("Boom head and sheaves", "Head plates, 3 sheaves, sheave guard and warning bands", [P((303, 319))]),
    ("Hoist rope and hook block", "Hoist rope, rope falls and hook block with hook and latch",
     [P((334, 334)), P((386, 387)), P((280, 298))]),
]

out, used = [], set()
for k, (title, sub, spec) in enumerate(STEPS):
    if spec == "wheels" or spec == "outriggers":
        key = "EZMC_Wheel" if spec == "wheels" else "EZMC_Outrigger"
        groups = {}
        for p in parts:
            if key in p["path"]:
                groups.setdefault(p["path"], []).append(p["o"])
        units = [groups[g] for g in sorted(groups, key=lambda g: -min(next(q for q in parts if q["o"] == o)["c"][0] for o in groups[g]))]
    else:
        units = spec
    for u in units:
        for o in u:
            assert o in idx, o
            assert o not in used, o
            used.add(o)
    out.append({"step": k + 1, "title": title, "sub": sub, "units": units})
missing = [p["o"] for p in parts if p["o"] not in used]
assert not missing, missing
json.dump({"steps": out, "count": len(used)}, open(dst, "w"), indent=1)
print("steps", len(out), "parts", len(used), "units", sum(len(s["units"]) for s in out))

# ---- timeline (24 fps), shared by the Blender frame render, the overlays and the video assembly ----
FPS = 24
INTRO_HOLD, SHATTER, FLOAT = 36, 30, 24
FLIGHT = 26
DUR = {2: 66, 4: 78, 6: 72, 7: 66, 11: 96}
t = INTRO_HOLD + SHATTER + FLOAT + 1
tl = {"fps": FPS, "intro_hold": [1, INTRO_HOLD], "shatter": [INTRO_HOLD, INTRO_HOLD + SHATTER],
      "float_end": INTRO_HOLD + SHATTER + FLOAT, "flight": FLIGHT}
for s in out:
    d = DUR.get(s["step"], 60)
    n = len(s["units"])
    spread = max(0, d - FLIGHT - 12)
    s["start"], s["end"] = t, t + d - 1
    s["unit_start"] = [t + (int(round(spread * i / float(n - 1))) if n > 1 else 0) for i in range(n)]
    t += d
tl["assembled"] = t - 1
tl["hold_end"] = t + 17
tl["turn"] = [t + 18, t + 18 + 168]
tl["last"] = t + 18 + 168 + 36
json.dump({"steps": out, "count": len(used), "timeline": tl}, open(dst, "w"), indent=1)
print(tl, "seconds", tl["last"] / float(FPS))
