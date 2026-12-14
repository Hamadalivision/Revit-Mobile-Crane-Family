# Parametric mobile crane: parameter schedule

Read from the saved family (`Parametric_Mobile_Crane.rfa`) through the Revit API, not typed by hand. "Drives geometry" means the parameter labels a dimension, is linked to an element parameter (extrusion start or end, nested family parameter, visibility or material), or feeds a formula that does. Defaults are the family defaults.

| Role | Count |
|---|---|
| user input, drives geometry | 44 |
| material (editable) | 11 |
| derived by formula, drives geometry | 72 |
| constant used in formulas | 3 |
| derived by formula, reporting only | 9 |
| EZ data (schedule/IFC), no geometry | 10 |
| Revit built-in | 12 |


## User input, drives geometry

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| BallastFitted | Constraints | Yes/No | 1 |  |
| BoomAngle | Constraints | Angle | 50.00 deg |  |
| BoomExtension | Constraints | Length | 18.600 m |  |
| HookHeight | Constraints | Length | 8.000 m |  |
| OutriggerReach | Constraints | Length | 3.650 m |  |
| OutriggerReachFL | Constraints | Length | 3.650 m |  |
| OutriggerReachFR | Constraints | Length | 3.650 m |  |
| OutriggerReachRL | Constraints | Length | 3.650 m |  |
| OutriggerReachRR | Constraints | Length | 3.650 m |  |
| OutriggerSupportHeight | Constraints | Length | 0.450 m |  |
| OutriggersDeployed | Constraints | Yes/No | 1 |  |
| SlewAngle | Constraints | Angle | 0.00 deg |  |
| Tele1Ext | Constraints | Length | 3.100 m |  |
| Tele2Ext | Constraints | Length | 3.100 m |  |
| Tele3Ext | Constraints | Length | 3.100 m |  |
| Tele4Ext | Constraints | Length | 3.100 m |  |
| Tele5Ext | Constraints | Length | 3.100 m |  |
| Tele6Ext | Constraints | Length | 3.100 m |  |
| UniformOutriggers | Constraints | Yes/No | 1 |  |
| UniformTelescoping | Constraints | Yes/No | 1 |  |
| BoomAngleMax | Data | Angle | 82.00 deg |  |
| Axle3X | Dimensions | Length | 0.500 m |  |
| AxleSpacing12 | Dimensions | Length | 2.480 m |  |
| AxleSpacing23 | Dimensions | Length | 2.860 m |  |
| AxleSpacing34 | Dimensions | Length | 1.670 m |  |
| BallastTailRadius | Dimensions | Length | 4.710 m |  |
| CarrierCabHeight | Dimensions | Length | 3.050 m |  |
| CarrierWidth | Dimensions | Length | 2.550 m |  |
| CounterweightLength | Dimensions | Length | 0.900 m |  |
| FrontOverhang | Dimensions | Length | 2.241 m |  |
| OutriggerFrontX | Dimensions | Length | 4.729 m |  |
| OutriggerRearBack | Dimensions | Length | 2.717 m |  |
| PadSize | Dimensions | Length | 0.500 m |  |
| PadThickness | Dimensions | Length | 0.100 m |  |
| PivotHeight | Dimensions | Length | 3.520 m |  |
| PivotOffset | Dimensions | Length | 2.025 m |  |
| RearOverhang | Dimensions | Length | 2.300 m |  |
| SlewRingTop | Dimensions | Length | 2.050 m |  |
| SuperstructureWidth | Dimensions | Length | 2.500 m |  |
| TailSwingRadius | Dimensions | Length | 3.770 m |  |
| TrackWidth | Dimensions | Length | 2.100 m |  |
| TyreDiameter | Dimensions | Length | 1.480 m |  |
| TyreWidth | Dimensions | Length | 0.445 m |  |
| UpperCabLength | Dimensions | Length | 1.950 m |  |

## Material (editable)

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| CableMaterial | Materials and Finishes | Material | EZMC_Steel_Cable |  |
| ChassisMaterial | Materials and Finishes | Material | EZMC_Chassis_DarkGrey |  |
| CounterweightMaterial | Materials and Finishes | Material | EZMC_Counterweight_Grey |  |
| CylinderRodMaterial | Materials and Finishes | Material | EZMC_Cylinder_Chrome |  |
| GlassMaterial | Materials and Finishes | Material | EZMC_Glass |  |
| HookMaterial | Materials and Finishes | Material | EZMC_Hook |  |
| LadderHandrailMaterial | Materials and Finishes | Material | EZMC_Ladder_Handrail |  |
| PaintMaterial | Materials and Finishes | Material | EZMC_Yellow_Paint |  |
| RimMaterial | Materials and Finishes | Material | EZMC_Rim_Grey |  |
| StabilizerMaterial | Materials and Finishes | Material | EZMC_Stabilizer |  |
| TyreMaterial | Materials and Finishes | Material | EZMC_Tyre_Black |  |

## Derived by formula, drives geometry

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| BoomAngleEff | Constraints | Angle | 50.00 deg | `if(BoomAngle > BoomAngleMax, BoomAngleMax, if(BoomAngle < Angle0, Angle0, BoomAngle))` |
| SlewDim | Constraints | Angle | 0.00 deg | `if(SlewAngle > Angle180, SlewAngle - Angle360, if(SlewAngle < Angle0 - Angle180, SlewAngle + Angle360, SlewAngle))` |
| BoomTotalLength | Data | Length | 30.000 m | `11400 mm + SumExt` |
| EZ_MaxReach | Data | Length | 17.276 m | `HookRadius` |
| EZ_TailSwingRadius | Data | Length | 4.710 m | `if(BallastFitted, BallastTailRadius, TailSwingRadius)` |
| HookRadius | Data | Length | 17.276 m | `if(TipDXh - PivotOffset < 1000 mm, 1000 mm, TipDXh - PivotOffset)` |
| Axle1A | Dimensions | Length | 5.750 m | `Axle1X - 90 mm` |
| Axle1B | Dimensions | Length | 5.930 m | `Axle1X + 90 mm` |
| Axle1X | Dimensions | Length | 5.840 m | `Axle2X + AxleSpacing12` |
| Axle2A | Dimensions | Length | 3.270 m | `Axle2X - 90 mm` |
| Axle2B | Dimensions | Length | 3.450 m | `Axle2X + 90 mm` |
| Axle2X | Dimensions | Length | 3.360 m | `Axle3X + AxleSpacing23` |
| Axle3A | Dimensions | Length | 0.410 m | `Axle3X - 90 mm` |
| Axle3B | Dimensions | Length | 0.590 m | `Axle3X + 90 mm` |
| Axle4A | Dimensions | Length | 1.080 m | `Axle4Back - 90 mm` |
| Axle4B | Dimensions | Length | 1.260 m | `Axle4Back + 90 mm` |
| Axle4Back | Dimensions | Length | 1.170 m | `AxleSpacing34 - Axle3X` |
| AxleBot | Dimensions | Length | 0.650 m | `TyreR - 90 mm` |
| AxleTop | Dimensions | Length | 0.830 m | `TyreR + 90 mm` |
| BeaconTop | Dimensions | Length | 3.170 m | `CarrierCabHeight + 120 mm` |
| BeaconX0 | Dimensions | Length | 6.930 m | `CabRearX + 300 mm` |
| BeaconX1 | Dimensions | Length | 7.130 m | `CabRearX + 500 mm` |
| BodyHalf | Dimensions | Length | 1.275 m | `CarrierWidth / 2` |
| BodyHalfG | Dimensions | Length | 1.295 m | `BodyHalf + 20 mm` |
| BodyHalfIn | Dimensions | Length | 1.155 m | `BodyHalf - 120 mm` |
| BodyHalfStep | Dimensions | Length | 1.025 m | `BodyHalf - 250 mm` |
| BumperX | Dimensions | Length | 8.201 m | `CabFrontX + 120 mm` |
| CabFrontX | Dimensions | Length | 8.081 m | `Axle1X + FrontOverhang` |
| CabGlassTop | Dimensions | Length | 2.930 m | `CarrierCabHeight - 120 mm` |
| CabGlassX | Dimensions | Length | 8.093 m | `CabFrontX + 12 mm` |
| CabRearX | Dimensions | Length | 6.630 m | `Axle1X + TyreR + 50 mm` |
| CabWinBack | Dimensions | Length | 6.780 m | `CabRearX + 150 mm` |
| CabWinFront | Dimensions | Length | 7.961 m | `CabFrontX - 120 mm` |
| CabWinTop | Dimensions | Length | 2.900 m | `CarrierCabHeight - 150 mm` |
| DeckBottom | Dimensions | Length | 1.520 m | `TyreDiameter + 40 mm` |
| DeckTop | Dimensions | Length | 1.800 m | `DeckBottom + 280 mm` |
| EZ_MaxReach_Inner | Dimensions | Length | 16.876 m | `EZ_MaxReach - 400 mm` |
| EngineBack | Dimensions | Length | 2.170 m | `RearX - 1300 mm` |
| EngineTop | Dimensions | Length | 2.000 m | `DeckTop + 200 mm` |
| GrilleX | Dimensions | Length | 8.101 m | `CabFrontX + 20 mm` |
| HeadlightX | Dimensions | Length | 8.121 m | `CabFrontX + 40 mm` |
| MirrorArmX0 | Dimensions | Length | 7.781 m | `CabFrontX - 300 mm` |
| MirrorArmX1 | Dimensions | Length | 7.831 m | `CabFrontX - 250 mm` |
| MirrorIn | Dimensions | Length | 1.475 m | `BodyHalf + 200 mm` |
| MirrorOut | Dimensions | Length | 1.545 m | `BodyHalf + 270 mm` |
| MirrorX0 | Dimensions | Length | 7.771 m | `CabFrontX - 310 mm` |
| ReachFLEff | Dimensions | Length | 3.650 m | `if(OutriggersDeployed, if(UniformOutriggers, if(OutriggerReach > 3650 mm, 3650 mm, if(OutriggerReach < 1400 mm, 1400 mm, OutriggerReach)), if(OutriggerReachFL > 3650 mm, 3650 mm, if(OutriggerReachFL < 1400 mm, 1400 mm, OutriggerReachFL))), 1140 mm)` |
| ReachFREff | Dimensions | Length | 3.650 m | `if(OutriggersDeployed, if(UniformOutriggers, if(OutriggerReach > 3650 mm, 3650 mm, if(OutriggerReach < 1400 mm, 1400 mm, OutriggerReach)), if(OutriggerReachFR > 3650 mm, 3650 mm, if(OutriggerReachFR < 1400 mm, 1400 mm, OutriggerReachFR))), 1140 mm)` |
| ReachRLEff | Dimensions | Length | 3.650 m | `if(OutriggersDeployed, if(UniformOutriggers, if(OutriggerReach > 3650 mm, 3650 mm, if(OutriggerReach < 1400 mm, 1400 mm, OutriggerReach)), if(OutriggerReachRL > 3650 mm, 3650 mm, if(OutriggerReachRL < 1400 mm, 1400 mm, OutriggerReachRL))), 1140 mm)` |
| ReachRREff | Dimensions | Length | 3.650 m | `if(OutriggersDeployed, if(UniformOutriggers, if(OutriggerReach > 3650 mm, 3650 mm, if(OutriggerReach < 1400 mm, 1400 mm, OutriggerReach)), if(OutriggerReachRR > 3650 mm, 3650 mm, if(OutriggerReachRR < 1400 mm, 1400 mm, OutriggerReachRR))), 1140 mm)` |
| RearBumperIn | Dimensions | Length | 3.370 m | `RearX - 100 mm` |
| RearX | Dimensions | Length | 3.470 m | `Axle4Back + RearOverhang` |
| SideBoxX1 | Dimensions | Length | 2.550 m | `if(Axle2X - TyreR - 70 mm > 2250 mm, Axle2X - TyreR - 70 mm, 2250 mm)` |
| StepX0 | Dimensions | Length | 6.730 m | `CabRearX + 100 mm` |
| StepX1 | Dimensions | Length | 7.230 m | `CabRearX + 600 mm` |
| SumExt | Dimensions | Length | 18.600 m | `Tele1ExtEff + Tele2ExtEff + Tele3ExtEff + Tele4ExtEff + Tele5ExtEff + Tele6ExtEff` |
| SupportHeightEff | Dimensions | Length | 0.450 m | `if(OutriggersDeployed, OutriggerSupportHeight, 50 mm)` |
| TailLightX | Dimensions | Length | 3.500 m | `RearX + 30 mm` |
| Tele1ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele1Ext > 8100 mm, 8100 mm, if(Tele1Ext < 0 mm, 0 mm, Tele1Ext)))` |
| Tele2ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele2Ext > 8100 mm, 8100 mm, if(Tele2Ext < 0 mm, 0 mm, Tele2Ext)))` |
| Tele3ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele3Ext > 8100 mm, 8100 mm, if(Tele3Ext < 0 mm, 0 mm, Tele3Ext)))` |
| Tele4ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele4Ext > 8100 mm, 8100 mm, if(Tele4Ext < 0 mm, 0 mm, Tele4Ext)))` |
| Tele5ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele5Ext > 8100 mm, 8100 mm, if(Tele5Ext < 0 mm, 0 mm, Tele5Ext)))` |
| Tele6ExtEff | Dimensions | Length | 3.100 m | `if(UniformTelescoping, if(BoomExtension > 48600 mm, 8100 mm, if(BoomExtension < 0 mm, 0 mm, BoomExtension / 6)), if(Tele6Ext > 8100 mm, 8100 mm, if(Tele6Ext < 0 mm, 0 mm, Tele6Ext)))` |
| TipDXh | Dimensions | Length | 19.301 m | `(BoomTotalLength - 300 mm) * cos(BoomAngleEff) + 150 mm * sin(BoomAngleEff) + 95 mm` |
| TrackHalf | Dimensions | Length | 1.050 m | `TrackWidth / 2` |
| TyreR | Dimensions | Length | 0.740 m | `TyreDiameter / 2` |
| VisorX | Dimensions | Length | 8.221 m | `CabFrontX + 140 mm` |
| VisorZ0 | Dimensions | Length | 2.950 m | `CabGlassTop + 20 mm` |
| VisorZ1 | Dimensions | Length | 3.000 m | `CabGlassTop + 70 mm` |
| WalkTop | Dimensions | Length | 1.812 m | `DeckTop + 12 mm` |
| WiperX | Dimensions | Length | 8.126 m | `CabFrontX + 45 mm` |

## Constant used in formulas

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| Angle0 | Data | Angle | 0.00 deg |  |
| Angle180 | Data | Angle | 180.00 deg |  |
| Angle360 | Data | Angle | 360.00 deg |  |

## Derived by formula, reporting only

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| ChassisLength | Data | Length | 11.551 m | `CabFrontX + RearX` |
| EZ_BoomLength | Data | Length | 30.000 m | `BoomTotalLength` |
| EZ_MachineHeight | Data | Length | 4.000 m | `PivotHeight + 480 mm` |
| EZ_MachineLength | Data | Length | 32.685 m | `OverallLength` |
| EZ_MachineWidth | Data | Length | 2.550 m | `CarrierWidth` |
| EZ_MaxHeight | Data | Length | 26.951 m | `PivotHeight + BoomTotalLength * sin(BoomAngleEff) + 450 mm` |
| OverallLength | Data | Length | 32.685 m | `if(BoomTotalLength - PivotOffset > CabFrontX + 120 mm, BoomTotalLength - PivotOffset, CabFrontX + 120 mm) + if(BallastFitted, BallastTailRadius, TailSwingRadius)` |
| Wheelbase | Data | Length | 7.010 m | `AxleSpacing12 + AxleSpacing23 + AxleSpacing34` |
| MirrorArm | Dimensions | Length | 1.525 m | `BodyHalf + 250 mm` |

## EZ data (schedule/IFC), no geometry

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| EZ_CabEyeHeight | Data | Length | 3.450 m |  |
| EZ_HasAntiDropDevice | Data | Yes/No | 0 |  |
| EZ_TurningRadius | Data | Length | 0.000 m |  |
| EZ_AssignedTo | Identity Data | Text |  |  |
| EZ_Class | Identity Data | Text | equipment |  |
| EZ_EquipmentType | Identity Data | Text | mobile_crane |  |
| EZ_ID | Identity Data | Text |  |  |
| EZ_MakeModel | Identity Data | Text | Generic 4-axle all-terrain mobile crane, 90 t class, 6-section telescopic boom |  |
| EZ_Role | Identity Data | Text |  |  |
| EZ_SourceRef | Identity Data | Text |  |  |

## Revit built-in

| Parameter | Group | Type | Default | Formula |
|---|---|---|---|---|
| Default Elevation | Constraints | Length | 0.000 m |  |
| Export Type to IFC As | IFC Parameters | Text |  |  |
| Type IFC Predefined Type | IFC Parameters | Text |  |  |
| Assembly Code | Identity Data | Text |  |  |
| Cost | Identity Data | Currency |  |  |
| Description | Identity Data | Text |  |  |
| Keynote | Identity Data | Text |  |  |
| Manufacturer | Identity Data | Text |  |  |
| Model | Identity Data | Text |  |  |
| Type Comments | Identity Data | Text |  |  |
| Type Image | Identity Data | Image |  |  |
| URL | Identity Data | URL |  |  |
