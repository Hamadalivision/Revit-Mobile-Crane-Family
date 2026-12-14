# Parametric mobile crane: dimensional specification

## Model identification

The reference image shows a scale model of a 4-axle all-terrain crane with a yellow carrier and superstructure, a 6-section telescopic boom, 4 outriggers and a single luffing cylinder. Axle count, cab layout, boom proportions and outrigger layout match the **Liebherr LTM 1090-4.2** (90 t class). This identification is **probable, not certain**: a scale model does not carry a type plate. The research family records this in `EZ_MakeModel`. The brand-free product copy (`Parametric_Mobile_Crane.rfa`) says only "Generic 4-axle all-terrain mobile crane, 90 t class" and leaves `EZ_SourceRef` blank.

Source used for verified values: the manufacturer's technical data brochure for that crane (dimension drawing p.3; counterweight p.8; boom range pp.24-25). It is kept in the project specs folder.

## Status key

- **Verified**: read directly from the brochure dimension drawing or tables.
- **Estimated**: scaled from the drawing or the reference image, or derived from verified values. Typical error ±10 %.
- **Assumed**: a modelling choice with no published source.

Origin of the family is the slew centre at ground level. +X is the driving direction (cab end) and Z is up.

## Carrier

| Item | Parameter | Value | Status | Note |
|---|---|---|---|---|
| Overall length, travel (boom over cab) | (measured in the model) | 13.39 m | Verified | p.3 "13390". The model measures 13.32 m (boom head 9.55 m ahead of the slew centre + 3.77 m tail), 0.07 m short |
| Chassis length | ChassisLength (report) | 11.551 m | Verified | p.3 "11551" |
| Overall width | CarrierWidth | 2.55 m | Verified | p.3 table B, 445/95 R 25 |
| Travel height | EZ_MachineHeight (boom down) | 4.00 m | Verified | p.3 table A |
| Track width | TrackWidth | 2.10 m | Verified | p.3 table C |
| Axle spacing 1-2 | AxleSpacing12 | 2.48 m | Verified | p.3 |
| Axle spacing 2-3 | AxleSpacing23 | 2.86 m | Verified | p.3 |
| Axle spacing 3-4 | AxleSpacing34 | 1.67 m | Verified | p.3 |
| Axle 3 behind slew centre | Axle3X | 0.50 m | Verified | p.3 "500" |
| Front overhang (axle 1 to cab front) | FrontOverhang | 2.241 m | Verified | p.3 "2241" |
| Rear overhang (axle 4 to rear) | RearOverhang | 2.30 m | Verified | p.3 "2300" |
| Tyres | TyreDiameter / TyreWidth | 1.48 m / 0.445 m | Estimated | from size 445/95 R 25: 25 in rim + 2 x 95 % x 445 mm |
| Carrier cab height | CarrierCabHeight | 3.05 m | Estimated | scaled from drawing |
| Deck height | DeckTop | 1.80 m | Estimated | tyre + 0.32 m |
| Steps, ladders, mirrors, lights, bumper | fixed offsets | various | Assumed | appearance only |

## Outriggers

| Item | Parameter | Value | Status | Note |
|---|---|---|---|---|
| Front beam from slew centre | OutriggerFrontX | 4.729 m | Verified | p.3 "4729" |
| Rear beam behind slew centre | OutriggerRearBack | 2.717 m | Verified | p.3 "2717" (sum 7.446 m) |
| Full lateral base | 2 x (OutriggerReach + PadSize/2) | 7.30 m | Verified | p.3 "7300" |
| Max reach per side (beam end) | OutriggerReach max | 3.65 m | Verified | 7.30 / 2 |
| Intermediate bases | OutriggerReach | 4.81 / 6.055 m bases | Verified | p.3. Any value from 1.4 to 3.65 m is accepted |
| Stowed position | (fixed) | pad centre 1.14 m, jack outer face 1.27 m | Assumed | keeps the stowed outriggers inside the 2.55 m width; pads are hidden when stowed because they travel separately |
| Jack stroke | OutriggerSupportHeight | 0.45 m default | Estimated | |
| Pad size / thickness | PadSize / PadThickness | 0.50 / 0.10 m | Estimated | |

## Superstructure and boom

| Item | Parameter | Value | Status | Note |
|---|---|---|---|---|
| Boom pivot ahead of slew centre | PivotOffset | 2.025 m | Verified | p.3 "2025" |
| Boom pivot height | PivotHeight | 3.52 m | Estimated | gives 4.00 m travel height with boom down |
| Tail radius, base counterweight | TailSwingRadius | 3.77 m | Verified | p.3 / p.8 |
| Tail radius, VarioBallast | BallastTailRadius | 4.71 m | Verified | p.3 / p.8 |
| Boom length retracted / extended | BoomTotalLength | 11.4 m / 60.0 m | Verified | p.3 "11400", pp.24-25 |
| Telescopic sections | Tele1..6Ext | 6, each 0 to 8.1 m | Estimated | (60.0 - 11.4) / 6, equal sharing assumed |
| Section length | (fixed) | 10.15 m | Estimated | |
| Max boom angle | BoomAngleMax | 82° | Estimated | typical for the class |
| Superstructure width | SuperstructureWidth | 2.50 m | Estimated | |
| Counterweight block length | CounterweightLength | 0.90 m | Estimated | |
| Operator cab length | UpperCabLength | 1.95 m | Estimated | |
| Slewing ring top | SlewRingTop | 2.05 m | Estimated | |
| Head sheaves, hook block, luffing cylinder geometry | fixed | various | Estimated | proportions from the image |
| Cab eye height | EZ_CabEyeHeight | 3.45 m | Assumed | |

## Values the family reports (default state)

BoomAngle 50°, BoomExtension 18.6 m, outriggers fully out, VarioBallast fitted.

| Report | Value |
|---|---|
| EZ_BoomLength | 30.00 m |
| EZ_MaxReach (hook radius) | 17.28 m |
| EZ_MaxHeight | 26.95 m |
| EZ_TailSwingRadius | 4.71 m |
| EZ_MachineWidth | 2.55 m |
