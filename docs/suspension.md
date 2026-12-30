# Open suspension, concept v0.1

Double wishbones and rack steering in front, five links behind, on air springs
with active anti-roll bars.

Status: concept. The geometry is solved in 3D; nothing has been built or driven.

![Links and tires](../hardware/suspension/out/open_suspension.png)

Files: [`suspension.toml`](../hardware/suspension/suspension.toml) (every joint),
[`suspension.py`](../hardware/suspension/suspension.py) and
[`open_suspension.step`](../hardware/suspension/out/open_suspension.step).

## Results

<!-- results: written by hardware/suspension/suspension.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Front: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Front: toe change within 50 mm of travel | 0.06 ° | at most 0.25 ° | yes |
| Front: camber gained in bump, at least | 0.016 °/mm | at least 0.006 °/mm | yes |
| Front: camber gained in bump, at most | 0.016 °/mm | at most 0.030 °/mm | yes |
| Front: half-track change within 50 mm | 8.0 mm | at most 16.0 mm | yes |
| Front: roll center height, at least | 81 mm | at least 20 mm | yes |
| Front: roll center height, at most | 81 mm | at most 190 mm | yes |
| Front: scrub radius | 37 mm | at most 60 mm | yes |
| Front: caster, at least | 5.5 ° | at least 3.0 ° | yes |
| Front: caster, at most | 5.5 ° | at most 9.0 ° | yes |
| Rear: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Rear: toe change within 50 mm of travel | 0.01 ° | at most 0.25 ° | yes |
| Rear: camber gained in bump, at least | 0.018 °/mm | at least 0.006 °/mm | yes |
| Rear: camber gained in bump, at most | 0.018 °/mm | at most 0.030 °/mm | yes |
| Rear: half-track change within 50 mm | 9.8 mm | at most 16.0 mm | yes |
| Rear: roll center height, at least | 110 mm | at least 20 mm | yes |
| Rear: roll center height, at most | 110 mm | at most 190 mm | yes |
| Front: closest link to the crash rail (upper rear) | 73 mm | at least 8 mm | yes |
| Rear: closest link to the crash rail (upper rear) | 14 mm | at least 8 mm | yes |
| Front: rack travel for 35° on the inside wheel | 102 mm | at most 125 mm | yes |
| Front: outside wheel's angle then | 31.3 ° | at most 35.0 ° | yes |
| Front: share of ideal (Ackermann) steering difference | 44 % | at least 20 % | yes |
| Front: air spring pressure at gross weight | 7.6 bar | at most 16.0 bar | yes |
| Rear: air spring pressure at gross weight | 8.5 bar | at most 16.0 bar | yes |
| Roll at 1 g, springs alone | 6.0 ° | at most 9.0 ° | yes |
| Front: active bar torque for 2° per g | 921 Nm | at most 1,900 Nm | yes |
| Rear: active bar torque for 2° per g | 754 Nm | at most 1,900 Nm | yes |
| Links: lowest safety factor (rear lower rear, 1.2 g cornering, outer wheel) | 10.66 | at least 3.00 | yes |

| axle | roll center | camber gain | kingpin caster | scrub radius |
|---|---|---|---|---|
| Front | 81 mm | 1.6° per 100 mm | 5.5° | 37 mm |
| Rear | 110 mm | 1.8° per 100 mm | -10.8° | 43 mm |

| axle | wheel rate | spring rate | damping at the wheel | wheel hop |
|---|---|---|---|---|
| Front | 43 N/mm | 113 N/mm | 3,706 Ns/m | 12.2 Hz |
| Rear | 52 N/mm | 106 N/mm | 3,982 Ns/m | 12.7 Hz |

| most loaded links | case | force | safety factor |
|---|---|---|---|
| rear lower rear | 1.2 g cornering, outer wheel | -24 kN | 10.7 |
| front lower rear | 1.1 g braking | -21 kN | 11.8 |
| front lower front | 1.1 g braking | +19 kN | 13.5 |
| front lower front | 1.2 g cornering, outer wheel | -17 kN | 15.7 |
| front upper front | 1.1 g braking | -9 kN | 17.5 |

<!-- end of results -->

## What the geometry changed elsewhere

* **BMIS wheel envelope.** The real steering axis is about 87 mm inboard of the one
  BMIS v0.3 assumed, so the tire left the published envelope by up to 36 mm.
  `suspension.py --envelope` now writes that envelope.
* **Steering rack.** It passes under the engine behind the wheels' steering
  arms. The V8's sump moved back to make room, and the powertrain interface
  now reserves the space.
* **Brakes.** The ball joints sit inboard of the disc, and the steering arm
  passes outside its edge.

## Not done

* Air spring, damper and half-shaft packaging, and the wheel carriers.
* Bushings, joints, fatigue, and bending of the lower arm under the spring.
* Tire behaviour, so no handling or stability result. Rear steering isn't
  modelled.
