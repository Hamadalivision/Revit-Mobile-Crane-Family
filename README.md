# Parametric mobile crane: Revit family (product package)

A parametric 4-axle all-terrain mobile crane (90 t class, 6-section telescopic boom) for Revit 2025. Native Revit geometry only, with nested families.

| Folder or file | Contents |
|---|---|
| `family/Parametric_Mobile_Crane.rfa` | Main family, brand-free |
| `family/EZ_MobileCrane.rfa` | The same family with research identity values (loaded in site_base_v01) |
| `family/nested/*.rfa` | Superstructure, Boom, BoomHead, LuffCylinder, HookBlock, Wheel, Outrigger, Jack |
| `renders/view_01..07` | Front, rear, left, right, top, bottom, isometric |
| `renders/config_01..06` | Retracted (transport), boom extended, boom elevated, outriggers deployed, outriggers stowed, slewed |
| `renders/hero_01..03` | Product shots |
| `docs/MobileCrane_Dimensional_Spec.md` | Dimensions, each marked verified, estimated or assumed |
| `docs/MobileCrane_Architecture.md` | Family structure and how each motion works |
| `docs/MobileCrane_Parameter_Schedule.md/.csv` | All 161 parameters, with formulas and whether each drives geometry |
| `docs/MobileCrane_Validation_Report.md` | Test results and limitations |
| `docs/MobileCrane_build_log.txt` | Raw output from the Revit test run |
| `scripts/` | Generator (`build_ez_mobilecrane_v3.py`), product/export script, Blender view script |

## Main controls (instance parameters)

| Parameter | What it does |
|---|---|
| SlewAngle | Rotates the superstructure. Any angle is accepted |
| BoomAngle | Raises the boom. Clamped to 0–82° |
| BoomExtension | Total telescoping, 0–48.6 m, giving a boom of 11.4–60 m |
| UniformTelescoping, Tele1Ext…Tele6Ext | Switch off UniformTelescoping to extend each section on its own |
| HookHeight | Height of the hook |
| OutriggersDeployed | Outriggers out, or stowed for travel |
| UniformOutriggers, OutriggerReach, OutriggerReachFL/FR/RL/RR | Outrigger reach, 1.4–3.65 m |
| OutriggerSupportHeight | Jack stroke |
| BallastFitted | Shows the ballast and sets the tail radius to 4.71 m (3.77 m without) |

Materials are set with 11 material parameters (PaintMaterial, ChassisMaterial, TyreMaterial and so on).

Incremental versions are kept in `04_scenes/revit/families/versions/` (`EZ_MobileCrane_v3_01` to `v3_04`; v3_04 is the reference-matching detailed version).
