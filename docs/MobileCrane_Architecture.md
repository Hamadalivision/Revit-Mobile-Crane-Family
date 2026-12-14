# Parametric mobile crane: family architecture

## Files

| File | Role |
|---|---|
| `Parametric_Mobile_Crane.rfa` | Main family, brand-free product copy (Generic Models, metric, Revit 2025) |
| `EZ_MobileCrane.rfa` | The same family under its research name, loaded in `site_base_v01.rvt` |
| `nested/EZMC_Superstructure.rfa` | Turntable, machinery house with louvres, three-slab counterweight with a chamfered top and red/white warning bands, angled operator cab (side-profile shape, front, roof and side glass, guard bars), railing, winch. Hosts the boom, cylinder and hook block |
| `nested/EZMC_Boom.rfa` | Oval base section plus 6 hollow oval telescopic sections (flat top, rounded corners, half-ellipse bottom) with collars. Base and section 1 yellow, sections 2–6 telescope grey. Cable run, cylinder eye lugs. Hosts the boom head |
| `nested/EZMC_BoomHead.rfa` | Shaped head plates following the sheave arc, 3 sheaves, sheave guard, red/white diagonal bands |
| `nested/EZMC_LuffCylinder.rfa` | Barrel, rod and base eye. Length is set by the host |
| `nested/EZMC_HookBlock.rfa` | Crosshead, rounded dark-grey side plates with red/white diagonal bands, 2 sheaves, shank, hook and latch |
| `nested/EZMC_Wheel.rfa` | Tyre carcass with 3 tread ribs and stepped shoulders, rim barrel, recessed disc, hub, 16 wheel nuts (8 instances) |
| `nested/EZMC_Outrigger.rfa` | Housing and sliding beam in chassis grey, hosts the jack (4 instances). JackMaterial passes the stabiliser colour to the jack |
| `nested/EZMC_Jack.rfa` | Round jack barrel in 7 alternating red/white bands, cap, chrome rod and square black pad. Rod length = support height. The pad hides when stowed |

All nested families are shared copies embedded in the main family. They are also saved separately so they can be edited and reloaded.

## Hierarchy

```
Parametric_Mobile_Crane (host; origin = slew centre at ground; +X = driving direction)
├─ carrier geometry: chassis, dark-grey deck, walkways, front body with air intake, shaped carrier cab
│  (side-profile prism with a sloped windscreen and roof, lower right-hand box), side window, grille, wipers,
│  sun visor, lights, front and rear bumpers, mirror arms, steps, ladders, storage box, fuel tank, axles,
│  slewing ring  (extrusions and profile prisms locked to reference planes)
├─ 8 × EZMC_Wheel        on the track planes, locked to the axle planes and the axle-height plane
├─ 4 × EZMC_Outrigger    locked to the front/rear outrigger planes; reach, jack and pad per corner
│  └─ EZMC_Jack  locked to the outrigger's reach plane
├─ slew reference line   angular dimension = SlewDim (from SlewAngle)
│  └─ EZMC_Superstructure  hosted on the slew line, so it rotates with it
│     ├─ luff reference line  angle = BoomAngleEff
│     │  └─ EZMC_Boom  hosted on the luff line
│     │     └─ EZMC_BoomHead  locked to the last section's end plane
│     ├─ cylinder reference line  both ends pinned (base clevis, boom eye)
│     │  └─ EZMC_LuffCylinder  length = formula from the boom angle
│     ├─ rope falls  (reference planes at the tip and at the hook height)
│     └─ EZMC_HookBlock  offset = HookHeight, locked to the tip plane
└─ EZ_Envelope_Visual rings: tail swing disc and hook reach ring (planning envelopes)
```

## How the motions work

- **Slewing.** A reference line starts at the origin and is pinned there. An angular dimension labelled `SlewDim` sets its direction. The superstructure is a work-plane-based nested family hosted on that line's plane, with "Always vertical" switched off, so it turns with the line. `SlewDim` wraps `SlewAngle` into ±180° so any angle can be typed.
- **Luffing.** A second reference line inside the superstructure starts at the boom pivot. Its angle is `BoomAngleEff`, which clamps `BoomAngle` to 0 to 82°. The boom family is hosted on it.
- **Telescoping.** Each section's start and end are formulas, for example `Start_k = Start_(k-1) + 0.05 m + Tele_kExtEff` and `End_k = Start_k + 10.15 m`. With `UniformTelescoping` on, `BoomExtension` is split evenly over the 6 sections. With it off, `Tele1Ext..Tele6Ext` are used individually. Each is clamped to 0 to 8.1 m.
- **Luffing cylinder.** Its line is pinned to the clevis on the superstructure and to the eye on the boom. Its length is `sqrt()` of the two points, so it always meets the boom.
- **Hook.** The rope falls run from the head sheave down to `HookHeight`. The hook block follows the tip plane horizontally.
- **Outriggers.** `OutriggersDeployed` switches between deployed and stowed. When stowed, the pad centre is at 1.14 m, the jacks are up and the pads are hidden, so nothing sticks out past the 2.55 m travel width. `UniformOutriggers` switches between one reach for all four and individual `OutriggerReachFL/FR/RL/RR`. Reaches are clamped to 1.4 to 3.65 m.
- **Ballast.** `BallastFitted` shows the VarioBallast block and switches the tail radius between 3.77 and 4.71 m.

## Guarding against bad input

Inputs never drive geometry directly. Each goes through an `...Eff` formula that clamps it, so out-of-range values cannot break the family:

- boom angle 0 to 82°
- extension 0 to 8.1 m per section
- reach 1.4 to 3.65 m
- slew wrapped to ±180°

Constants `Angle0`, `Angle180` and `Angle360` exist because Revit formulas cannot compare an angle with a bare number. No formula refers back to itself; Revit would refuse to save a circular reference.

## Materials

There is one material parameter per material class, so each can be swapped per type:

| Parameter | Default material |
|---|---|
| PaintMaterial | EZMC_Yellow_Paint |
| ChassisMaterial | EZMC_Chassis_DarkGrey |
| TyreMaterial | EZMC_Tyre_Black |
| RimMaterial | EZMC_Rim_Grey |
| CylinderRodMaterial | EZMC_Cylinder_Chrome |
| CableMaterial | EZMC_Steel_Cable |
| StabilizerMaterial | EZMC_Stabilizer |
| GlassMaterial | EZMC_Glass |
| LadderHandrailMaterial | EZMC_Ladder_Handrail |
| HookMaterial | EZMC_Hook |
| CounterweightMaterial | EZMC_Counterweight_Grey |

Lights use fixed materials: EZMC_Light_White, EZMC_Light_Amber and EZMC_Light_Red. Two more materials are set inside the nested families and can be changed there: EZMC_Telescope_Grey (telescopic sections 2–6, nested parameter TelescopeMaterial) and EZMC_Warning_White (white bands on jacks, counterweight, boom head and hook block).

## Build method

The family is generated by `build_ez_mobilecrane_v3.py`, run in Revit through its API. That gives a repeatable build: the same script rebuilds every nested family and the host, then runs the validation. There is no mesh, OBJ, IFC import or DirectShape anywhere: every solid is a native Revit extrusion driven by parameters. Shaped parts (cabs, windscreen, counterweight top, front body) are side-profile prisms: a polygon in the X–Z plane extruded across the width, with its straight faces locked to reference planes so the shape still follows the parameters (for example CarrierCabHeight and FrontOverhang). The OBJ files in the product folder are exported from the finished family, only to make the renders.
