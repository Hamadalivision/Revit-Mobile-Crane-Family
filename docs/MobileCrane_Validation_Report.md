# Parametric mobile crane: validation report

Every result below was produced by Revit 2025 through its API, on the saved family, on 8 December 2026 (version v3_04, the reference-matching pass). The raw output is in `MobileCrane_build_log.txt`. Nothing here is estimated or assumed to pass.

## 1. How the checks work

- **Flex tests.** One parameter is set to a test value inside a transaction. The family regenerates, the geometry is measured, and the change is rolled back. Measurements are taken from the real solids, including the solids inside nested families (tessellated edges, metres). Each result is compared with a value calculated independently from the design formulas, to a tolerance of 1 mm.
- **Revit errors.** A failure handler records every warning and error that Revit raises. If any parameter value makes Revit fail, that test is marked failed.
- **Combined states.** Several parameters are changed at once. Each state also runs a clash check: a pairwise Boolean intersection of every visible solid, with nested geometry included. Anything over 0.02 litre counts as a clash.
- **Materials.** Every solid must carry one of the named EZMC/EZ materials.
- **Save and reopen.** The saved RFA is opened again in a fresh session, regenerated and flexed.

## 2. Results

| Check | Result |
|---|---|
| Flex and state measurements | **70 of 70 passed** |
| Revit errors or warnings during flexing | **0** |
| Clash check, default state (388 solids) | **0 intersections** |
| Clash check, transport state (383 solids) | **0** |
| Clash check, full reach to the side | **0** |
| Clash check, steep boom to the rear | **0** |
| Clash check, asymmetric outriggers | **0** |
| Clash check, individual telescoping | **0** |
| Solids without an EZMC/EZ material | **0** |
| Family saved | yes, 63 top-level elements, 0 failures |
| Save, then reopen in a new session | opens, 161 parameters, nested families present, regenerates |
| Flex after reopening | BoomAngle 70°, BoomExtension 40 m, SlewAngle 90° and OutriggersDeployed off all regenerate correctly |
| Brand-free product copy | opens in the Revit UI, EZ_MakeModel generic, EZ_SourceRef blank |
| Loaded into site_base_v01.rvt | yes, family reloaded and project saved |

## 3. What the tests cover

| Function | Tests (abridged; the full list is in the log) |
|---|---|
| Boom elevation | 30°, 75° and 82° give the expected tip height. 95° is clamped to 82° |
| Telescoping | 0 m and 48.6 m give 11.4 m and 60 m booms. 60 m is clamped to 48.6 m. Individual sections (Tele1Ext…Tele6Ext) work |
| Hook | Hook heights of 0.5, 12 and 40 m. The hook stays under the boom tip |
| Slewing | 90°, 180°, 270° and −45° put the hook at the expected position. The carrier does not move with it |
| Counterweight | Ballast on or off gives a tail radius of 4.71 or 3.77 m. A custom 5.2 m radius works |
| Carrier | Axle spacings, axle 3 position, tyre diameter and width, track, width, cab height, front and rear overhangs |
| Outriggers | Uniform reach, out-of-range reach clamped, individual corners, stowed (inside the 2.55 m width), jack stroke, pad size, beam position |
| Superstructure | Pivot height, pivot offset, superstructure width |
| Planning envelopes | Reach ring and tail-swing disc follow the boom angle and the ballast |

## 4. Against the acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| RFA opens | Met | Reopened by the API and opened in the Revit UI |
| Resembles the reference | Met | `renders/`: 4-axle carrier with treaded tyres and rims, oval 6-section boom, round-jack outriggers, detailed cabs, stacked counterweight, hook block |
| Editable | Met | 116 parameters drive geometry: 44 user inputs and 72 derived. 11 material parameters. See the parameter schedule |
| Stable | Met | 70/70 checks, 0 Revit errors, guarded inputs, saves and reopens |
| Boom extension works | Met | Telescoping tests |
| Boom elevation works | Met | Luffing tests; the luffing cylinder follows |
| Outriggers work | Met | Outrigger tests |
| Upper structure rotates | Met | Slewing tests at 4 angles plus the slewed render |
| Materials correct | Met | 11 material classes plus 3 light colours; 0 solids without a material |
| All deliverables present | Met | See the README |

## 5. Limitations (honest list)

1. **Identification is probable, not certain.** The reference is a scale model. See the dimensional specification for which values are verified.
2. **LOD 300 to 350, not a manufacturer model.** Boom sections use an oval profile (flat top, rounded corners, elliptical bottom) with end collars. Cabs are shaped side-profile prisms with sloped glass, but have no door seams, handles or curved (double-curvature) panels. Edges are chamfered by profile, not filleted. Tyre tread uses circumferential ribs, not a block pattern. There is no lettering, decals or brand marks.
3. **Jacks are round with red/white bands and square pads,** in a separate nested family, `EZMC_Jack`.
4. **Stowed outrigger position is assumed:** pad centre at 1.14 m, pads hidden for travel.
5. **Equal telescoping by default.** Real cranes follow telescoping programmes. Individual sections can be set by switching off `UniformTelescoping`, but there is no programme table.
6. **No load chart.** `HookRadius` and `EZ_MaxReach` are geometric. They do not check lifting capacity.
7. **The luffing cylinder** is one cylinder with a fixed barrel length (2.4 m). Its rod length follows the boom.
8. **No steering.** Wheels do not steer. Suspension height is fixed.
9. **One unused helper parameter.** `MirrorArm` is computed but drives nothing (mirrors use `MirrorIn` and `MirrorOut`). It is harmless and labelled "reporting only" in the schedule.
10. **Clash-check tolerance.** Touching faces and overlaps under 0.02 litre are not reported.
11. **Renders.** The screenshots were rendered in Blender from OBJ files exported from the Revit family geometry. Revit's own image export crashed on this machine earlier. The geometry is identical; only lighting and materials are Blender's.
