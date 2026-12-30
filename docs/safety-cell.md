# Open safety cell, concept v0.1

The occupant cell and crash structure as a frame of steel and aluminium
members, sized by calculation.

**This is not evidence that the car is safe.** Hand methods choose a starting
design. Detailed crash simulation and real crash tests must follow before
anyone rides in it.

![Safety cell with the V8 and suspension in place](../hardware/safety_cell/out/chassis.png)

Files: [`cell.toml`](../hardware/safety_cell/cell.toml) (every node, member and
panel), [`safety_cell.py`](../hardware/safety_cell/safety_cell.py) and
[`safety_cell.step`](../hardware/safety_cell/out/safety_cell.step).

## The front crash rail

BMIS v0.3 left no room for a rail between the engine and the steered tire. The
fix has two parts:

1. **A correct wheel envelope.** It now follows the suspension's real motion,
   not a full-circle sweep.
2. **A lower rail.** It runs at 395 to 510 mm above the ground, under the
   cylinder heads. There the engine is narrow, and the rail meets the
   406 to 508 mm height of car bumpers.

The rail is a 90 x 115 mm aluminium tube with 4.7 mm walls. It clears the
wheel envelope by 22 mm (which holds 25 mm of its own), the engine space by
30 mm, and the steering and front drive by 12 mm.

## Results

<!-- results: written by hardware/safety_cell/safety_cell.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Torsional stiffness between suspension towers | 33.6 kNm/deg | at least 30.0 kNm/deg | yes |
| Roof strength over unloaded weight, one side | 4.8 | at least 4.0 | yes |
| Roof corner movement at that load, elastic | 9 mm | at most 127 mm | yes |
| Front: energy absorbed in 600 mm (need the 56 km/h crash energy) | 419 kJ | at least 340 kJ | yes |
| Front: average deceleration | 20.6 g | at most 26.0 g | yes |
| Front: rail behind the engine holds the front rail's peak | 467 kN | at least 303 kN | yes |
| Front: bending in the rail's step at mean load | 0.93 of strength | at most 1.00 of strength | yes |
| Rear: energy absorbed ahead of the battery (need the 80 km/h crash energy) | 181 kJ | at least 170 kJ | yes |
| Side pole: energy absorbed in 330 mm (need the 32 km/h crash energy) | 151 kJ | at least 111 kJ | yes |

| result | value |
|---|---|
| Cell and crash structure mass, with 12 % for joints | 435 kg |
| Front rail mean crush force, each | 189 kN |
| Rear rail mean crush force, each | 226 kN |
| Sill force against the pole | 301 kN |
| Members that limit roof strength | a pillar, header cross, b pillar low |

<!-- end of results -->

## Methods

* **Stiffness and roof:** 3D beam frame with shear panels. The roof figure is
  the largest load an elastic solution carries with every member inside its
  plastic strength, a lower bound if joints and stability hold. FMVSS 216a
  asks for [1.5 times the unloaded weight](https://www.nhtsa.gov/node/8476)
  between 2,722 and 4,536 kg gross; the 4.0 here is this project's goal.
* **Crash:** mean folding force of the tubes (Abramowicz and Wierzbicki)
  against crash energy. The pole case follows the
  [32 km/h, 75° test](https://www.nhtsa.gov/document/laboratory-test-procedure-fmvss-214p-rigid-pole-side-impact).
* **Assumed, not calculated:** 230 kN through the engine and subframe, 45 kN
  for each upper rail, 200 mm of engine travel, and 25 % of the rear crash
  energy taken by the barrier. The front and rear results depend on these.

## Not done

* Offset and small-overlap frontal crashes, side impact by a vehicle, and
  child-seat and seat-belt anchor loads.
* Joints, welds, triggers that make the rails fold in order, and buckling of
  whole assemblies.
* Occupant injury: airbags, belts and seats.
* **Battery position.** The rear crash has only 480 mm before the battery and
  6 % of energy in hand. Moving the battery forward would help.
