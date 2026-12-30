# Open brakes, concept v0.1

One caliper family that takes either carbon-ceramic or iron discs of the same
size, so a builder can choose light or affordable.

Status: concept. No dynamometer or vehicle tests.

![Front and rear brakes](../hardware/brakes/out/open_brakes.png)

| | front | rear |
|---|---|---|
| disc | 440 x 40 mm, ventilated | 410 x 32 mm, ventilated |
| caliper | 10 pistons, 28 to 36 mm | 4 pistons, 32 and 36 mm |
| circuit | front axle | rear axle, separate |
| parking | | electric, on the rear caliper |

Files: [`brakes.toml`](../hardware/brakes/brakes.toml),
[`brakes.py`](../hardware/brakes/brakes.py) and
[`open_brakes.step`](../hardware/brakes/out/open_brakes.step).

## Results

<!-- results: written by hardware/brakes/brakes.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Front pressure for 1.10 g at gross weight | 78 bar | at most 120 bar | yes |
| Rear pressure for the same stop | 72 bar | at most 120 bar | yes |
| Front pressure with hot pads | 94 bar | at most 120 bar | yes |
| Stop from 100 km/h | 42.7 m | at most 70.0 m | yes |
| Stop from 100 km/h on the rear circuit alone | 107.1 m | at most 168.0 m | yes |
| Deceleration with no electric boost (500 N on the pedal) | 0.49 g | at least 0.25 g | yes |
| Parking force on a 20 % grade | 12.3 kN | at least 6.1 kN | yes |
| Ceramic front disc after one stop from 196 mph | 619 °C | at most 900 °C | yes |
| Ceramic front disc after ten 200 to 100 km/h stops | 620 °C | at most 900 °C | yes |
| Iron front disc after one stop from 196 mph | 459 °C | at most 700 °C | yes |
| Iron front disc after ten 200 to 100 km/h stops | 565 °C | at most 700 °C | yes |
| Front caliper inside a 22 inch wheel | 251 mm radius | at most 262 mm radius | yes |
| Rear caliper inside a 22 inch wheel | 234 mm radius | at most 262 mm radius | yes |
| Front pad pressure | 2.0 MPa | at most 5.0 MPa | yes |

| disc | front ring | rear ring | all four | front, 196 mph stop | rear, 196 mph stop | front, ten stops |
|---|---|---|---|---|---|---|
| ceramic | 5.5 kg | 3.5 kg | 18 kg | 619 °C | 409 °C | 620 °C |
| iron | 16.5 kg | 10.6 kg | 54 kg | 459 °C | 309 °C | 565 °C |

| result | value |
|---|---|
| Front share of braking at the target | 71 % |
| Front effective radius | 180 mm |
| Piston area per side, front and rear | 4053 and 1822 mm² |

<!-- end of results -->

**Iron is a real option.** It adds about 36 kg over four wheels, but stays
within its temperature limit in both heat cases. Choosing it is the clearest
way to take cost out of the brakes.

## Notes

* Temperatures are averages for the whole disc. Surface hot spots are higher.
* The heat model counts motor regeneration, which isn't available when the
  battery is full. The tests must include that case.
* The stopping-distance limits (70 m, and 168 m with one circuit failed) need
  confirming against the current 49 CFR 571.135. NHTSA
  [proposed changes to it in 2026](https://public-inspection.federalregister.gov/2026-12981.pdf).
* **Not done:** caliper stiffness and stress, seals, pad compounds, disc
  attachment, noise, the brake-by-wire unit, and stability and anti-lock
  software.
