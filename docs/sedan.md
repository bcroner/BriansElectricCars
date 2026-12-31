# Open sports sedan, concept v0.1

A five-seat sedan on the SUV base's V8, gearbox, suspension, brakes and
steering, sitting lower and with its own safety cell.

Status: concept. Calculated and laid out in CAD; nothing has been built,
crash-tested or driven.

![The sedan from the side and from above](../hardware/cars/out/sedan.png)

The black outline is only one possible body. As with the SUV, a brand designs its own.

| | this sedan | Porsche Panamera Turbo S E-Hybrid ([published](#sources)) |
|---|---|---|
| power, engine and motor | 850 hp | 771 hp |
| 0 to 60 mph | 2.7 s, calculated | 2.8 s |
| top speed | 205 mph, limited for the tires | 202 mph |
| battery | 24 kWh | 25.9 kWh |
| curb weight | 2,347 kg, estimated | 2,409 kg |
| length, width, height | 4,950 x 2,010 x 1,430 mm | 5,054 x 1,937 x 1,423 mm |

Files: [`sedan.toml`](../hardware/cars/sedan.toml) (every number),
[`sedan_cell.toml`](../hardware/cars/sedan_cell.toml) (its safety cell),
[`cars.py`](../hardware/cars/cars.py) (calculations) and
[`sedan.step`](../hardware/cars/out/sedan.step).

## What it shares and what is new

| part | |
|---|---|
| V8, gearbox with its motor, radiators | the SUV's, unchanged, 35 mm lower |
| final drive | 2.83 instead of 3.08, for the higher speed |
| suspension links, steering, calipers | the SUV's; rear wheels 15 mm further in |
| front discs | 420 mm instead of 440: the bigger ones don't fit a 21 inch wheel |
| battery | 24 kWh instead of 34, above the rear differential |
| fuel tank | 70 L, a saddle over the propeller shaft |
| safety cell | same method and steels; car 210 mm lower, trunk instead of a liftgate |

## Results

<!-- results: written by hardware/cars/cars.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Engine and motors together | 850 hp | at least 850 hp | yes |
| 0 to 60 mph | 2.68 s | at most 2.80 s | yes |
| 0 to 200 km/h (124 mph) | 8.6 s | at most 10.5 s | yes |
| Top speed on the engine alone | 226 mph | at least 202 mph | yes |
| Stop from 100 km/h, brakes at the tires' limit | 34.2 m | at most 35.0 m | yes |
| Electric range at a steady 65 mph | 72 miles | at least 50 miles | yes |
| Curb mass, full tank, with body module | 2,347 kg | at most 2,409 kg | yes |
| Weight on the front wheels, at least | 53.7 % | at least 49.0 % | yes |
| Weight on the front wheels, at most | 53.7 % | at most 54.0 % | yes |
| Battery energy for the space it gets | 0.28 kWh per litre | at most 0.30 kWh per litre | yes |
| Sump above the ground | 180 mm | at least 130 mm | yes |
| Roof rail above the floor, front seats | 1,205 mm | at least 1,200 mm | yes |
| Trunk: battery's end to the rear bumper beam | 480 mm | at least 450 mm | yes |
| Fuel tank space | 75 L | at least 70 L | yes |
| Torsional stiffness between suspension towers | 35.7 kNm/deg | at least 30.0 kNm/deg | yes |
| Roof strength over unloaded weight, one side | 5.4 | at least 4.0 | yes |
| Roof corner movement at that load, elastic | 9 mm | at most 127 mm | yes |
| Front: energy absorbed in 600 mm (need the 56 km/h crash energy) | 419 kJ | at least 312 kJ | yes |
| Front: average deceleration | 20.6 g | at most 26.0 g | yes |
| Front: rail behind the crush zone holds the front rail's peak | 467 kN | at least 303 kN | yes |
| Front: bending in the rail's step at mean load | 0.93 of strength | at most 1.00 of strength | yes |
| Rear: energy absorbed ahead of the battery (need the 80 km/h crash energy) | 211 kJ | at least 166 kJ | yes |
| Side pole: energy absorbed in 330 mm (need the 32 km/h crash energy) | 151 kJ | at least 102 kJ | yes |
| Front: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Front: toe change within 50 mm of travel | 0.06 ° | at most 0.25 ° | yes |
| Front: camber gained in bump, at least | 0.016 °/mm | at least 0.006 °/mm | yes |
| Front: camber gained in bump, at most | 0.016 °/mm | at most 0.030 °/mm | yes |
| Front: half-track change within 50 mm | 7.7 mm | at most 16.0 mm | yes |
| Front: roll center height, at least | 74 mm | at least 20 mm | yes |
| Front: roll center height, at most | 74 mm | at most 190 mm | yes |
| Front: scrub radius | 42 mm | at most 60 mm | yes |
| Front: caster, at least | 5.5 ° | at least 3.0 ° | yes |
| Front: caster, at most | 5.5 ° | at most 9.0 ° | yes |
| Rear: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Rear: toe change within 50 mm of travel | 0.01 ° | at most 0.25 ° | yes |
| Rear: camber gained in bump, at least | 0.018 °/mm | at least 0.006 °/mm | yes |
| Rear: camber gained in bump, at most | 0.018 °/mm | at most 0.030 °/mm | yes |
| Rear: half-track change within 50 mm | 9.4 mm | at most 16.0 mm | yes |
| Rear: roll center height, at least | 101 mm | at least 20 mm | yes |
| Rear: roll center height, at most | 101 mm | at most 190 mm | yes |
| Front: closest link to the crash rail (upper rear) | 73 mm | at least 8 mm | yes |
| Rear: closest link to the crash rail (upper rear) | 9 mm | at least 8 mm | yes |
| Front: rack travel for 35° on the inside wheel | 102 mm | at most 125 mm | yes |
| Front: outside wheel's angle then | 31.3 ° | at most 35.0 ° | yes |
| Front: share of ideal (Ackermann) steering difference | 44 % | at least 20 % | yes |
| Roll at 1 g, springs alone | 4.5 ° | at most 9.0 ° | yes |
| Front: active bar torque for 1.5° per g | 773 Nm | at most 1,900 Nm | yes |
| Rear: active bar torque for 1.5° per g | 633 Nm | at most 1,900 Nm | yes |
| Links: lowest safety factor (rear lower rear, 1.2 g cornering, outer wheel) | 12.82 | at least 3.00 | yes |
| Front tire to the crash rail, all steering and travel | 74 mm | at least 15 mm | yes |
| Front pressure for 1.15 g at gross weight | 76 bar | at most 120 bar | yes |
| Rear pressure for the same stop | 58 bar | at most 120 bar | yes |
| Front pressure with hot pads | 91 bar | at most 120 bar | yes |
| Stop from 100 km/h on the rear circuit alone | 116.9 m | at most 168.0 m | yes |
| Deceleration with no electric boost (500 N on the pedal) | 0.55 g | at least 0.25 g | yes |
| Parking force on a 20 % grade | 12.9 kN | at least 5.5 kN | yes |
| Ceramic front disc after one stop from 226 mph | 806 °C | at most 900 °C | yes |
| Ceramic front disc after ten 200 to 100 km/h stops | 619 °C | at most 900 °C | yes |
| Front caliper inside a 21 inch wheel | 241 mm radius | at most 249 mm radius | yes |
| Rear caliper inside a 21 inch wheel | 229 mm radius | at most 249 mm radius | yes |
| Front pad pressure | 1.9 MPa | at most 5.0 MPa | yes |
| Top speed at full engine power, 35 °C: coolant back to the engine | 82 °C | at most 95 °C | yes |
| Race track, average of a lap, 35 °C: coolant back to the engine | 94 °C | at most 95 °C | yes |
| 6 % climb at gross weight, 105 km/h, 43 °C: coolant back to the engine | 70 °C | at most 95 °C | yes |
| Full torque at 3,500 rpm, 120 km/h, 25 °C: charge air | 44 °C | at most 45 °C | yes |
| Coolant pressure loss, radiators and hoses | 70 kPa | at most 100 kPa | yes |

| result | value |
|---|---|
| 0 to 100 km/h | 2.79 s |
| 0 to 100 mph | 5.9 s |
| Quarter mile | 10.5 s at 137 mph |
| Cornering at 100 and 250 km/h | 1.11 g and 1.13 g |
| Downforce at 250 km/h | 74 kg |
| Center of gravity, with driver | 546 mm above the ground, 1388 mm behind the front axle |
| Mass of the safety cell | 409 kg |
| Overall gear ratios | 11.64, 8.49, 6.51, 4.44, 3.55, 2.83, 2.25, 1.94 |

| mass | kg | behind front axle, mm | above ground, mm |
|---|---|---|---|
| SUV base as published, lowered | +2330 | 1470 | 540 |
| safety cell: lower, no liftgate frame | -25 | 2600 | 1050 |
| battery: 24 kWh instead of 34 | -65 | 3300 | 420 |
| smaller windows | -18 | 2300 | 1150 |
| trunk lid instead of a liftgate | -22 | 3700 | 1050 |
| smaller wheels, tires and front discs | -18 | 1500 | 365 |
| fuel: 70 L instead of 85, smaller tank | -15 | 2650 | 420 |
| smaller cabin: trim, carpet, seats | -30 | 1900 | 700 |
| reserve | +30 | 1500 | 600 |
| body module | +180 | 1700 | 750 |

<!-- end of results -->

## How far to trust it

* **Launch times.** The same model gives 2.92 s to 100 km/h for the Panamera,
  which Porsche publishes as 2.9 s. The tires' grip of 1.20 is what makes it
  match.
* **Mass** is the SUV base's target plus estimated changes. The SUV's own
  figure is a target too, so nothing here has been weighed.
* **Crash figures** are hand calculations. They choose a starting design and
  don't show that the car is safe.

## Not done

* Its own body mounting points, lamp zones and rules for brands (the SUV's
  [BMIS](body-mount-interface.md) doesn't fit this body).
* Doors, seats, windows, trunk size and child seats.
* It is wide: 2,010 mm, about 70 mm more than the Panamera, because it keeps the
  SUV's track. A narrower car would need new front rails and suspension arms.
* Offset and side crashes, air flow and handling.

## Sources

* Porsche: [technical data, Panamera Turbo S E-Hybrid](https://newsroom.porsche.com/dam/jcr:5aaa7065-9d46-4a87-bcbe-932acc671f60/pag-panamera-turbo-s-e-hybrid-td-en.pdf),
  [Porsche Canada](https://www.porsche.com/canada/en/models/panamera/panamera-models/panamera-turbo-s-e-hybrid/) and
  [US configurator](https://configurator.porsche.com/en-US/mode/model/YAAFH1.pdf).
