# Open hybrid supercar, concept v0.1

A two-seat car with the open V8 behind the seats, one electric motor in the
rear transaxle and two more driving the front wheels.

Status: concept. Calculated and laid out in CAD; nothing has been built,
crash-tested or driven.

![The supercar from the side and from above](../hardware/cars/out/supercar.png)

The black outline is only one possible body. A brand designs its own.

| | this supercar | Lamborghini Temerario ([published](#sources)) | Ferrari 849 Testarossa ([published](#sources)) |
|---|---|---|---|
| power, engine and motors | 981 hp | 907 hp | 1,036 hp |
| 0 to 100 km/h | 2.5 s, calculated | 2.7 s | under 2.3 s |
| top speed | 219 mph, calculated | 213 mph | over 205 mph |
| battery | 9 kWh | 3.8 kWh | 7.45 kWh usable |
| weight | 1,838 kg with fuel, estimated | 1,690 kg dry | 1,570 kg dry |
| length | 4,720 mm | 4,706 mm | 4,718 mm |

**It is heavier than both.** Without fuel and other liquids it is about
1,750 kg. The larger battery is part of the reason.

Files: [`supercar.toml`](../hardware/cars/supercar.toml) (every number),
[`supercar_cell.toml`](../hardware/cars/supercar_cell.toml) (its safety cell),
[`cars.py`](../hardware/cars/cars.py) (calculations) and
[`supercar.step`](../hardware/cars/out/supercar.step).

## Why it can't use the SUV's gearbox

The SUV's gearbox has its motor around the engine's crank line. Behind the seats
that motor would hold the engine high, and it would sit where the half-shafts
to the rear wheels have to pass. So the supercar gets its own **8-speed dual-clutch transaxle**:

* The motor moves to the back, geared to the shaft of gears 1, 3, 5 and 7.
* The crank line drops from 470 to 265 mm above the ground.
* The half-shafts cross 90 mm above the input shaft, almost level with the wheels.

Only its main sizes are worked out: clutches, center distance, tooth contact stress and
length. Its shafts, bearings, housing and controls aren't designed.

## What else is new

| part | |
|---|---|
| V8 | same engine with a flat, dry sump; new exhaust outlets needed |
| front drive | two 110 kW motors, one per wheel; they also drive in reverse and on electricity alone |
| battery | 9 kWh in the tunnel between the seats, in two parts; must give 265 kW for 10 seconds |
| safety cell | steel around the cabin, aluminum in front and behind |
| cooling | three radiators in the nose; the two charge-air coolers sit beside the engine, each with a slim radiator |
| suspension links, steering, calipers | the SUV's, moved |

## Results

<!-- results: written by hardware/cars/cars.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Engine and motors together | 981 hp | at least 906 hp | yes |
| 0 to 60 mph | 2.41 s | at most 2.60 s | yes |
| 0 to 200 km/h (124 mph) | 6.3 s | at most 7.1 s | yes |
| Top speed on the engine alone | 219 mph | at least 213 mph | yes |
| Stop from 100 km/h, brakes at the tires' limit | 31.8 m | at most 32.0 m | yes |
| Electric range at a steady 65 mph | 28 miles | at least 16 miles | yes |
| Curb mass, full tank, with body module | 1,838 kg | at most 1,850 kg | yes |
| Weight on the front wheels, at least | 45.7 % | at least 40.0 % | yes |
| Weight on the front wheels, at most | 45.7 % | at most 46.0 % | yes |
| Battery energy for the space it gets | 0.13 kWh per litre | at most 0.15 kWh per litre | yes |
| Transaxle: weaker clutch's torque over the engine's, with margin | 1.27 | at least 1.00 | yes |
| Transaxle: tooth contact stress, first gear | 1,405 MPa | at most 1,700 MPa | yes |
| Transaxle: tooth contact stress, other gears | 1,387 MPa | at most 1,500 MPa | yes |
| Half-shafts above the input shaft, center to center | 90 mm | at least 84 mm | yes |
| Rear half-shaft angle | 1.1 ° | at most 4.0 ° | yes |
| Crankshaft's sweep above the dry sump's floor | 54 mm | at least 20 mm | yes |
| Engine to the back of the driver's head | 111 mm | at least 60 mm | yes |
| Engine to the fuel tank | 106 mm | at least 60 mm | yes |
| Fuel tank space | 70 L | at least 65 L | yes |
| Helmet to the roof's outside | 93 mm | at least 45 mm | yes |
| Engine to the rear rails, each side | 121 mm | at least 25 mm | yes |
| Rear crush space behind the transaxle | 555 mm | at least 520 mm | yes |
| Torsional stiffness between suspension towers | 30.6 kNm/deg | at least 30.0 kNm/deg | yes |
| Roof strength over unloaded weight, one side | 4.8 | at least 4.0 | yes |
| Roof corner movement at that load, elastic | 7 mm | at most 127 mm | yes |
| Front: energy absorbed in 610 mm (need the 56 km/h crash energy) | 269 kJ | at least 240 kJ | yes |
| Front: average deceleration | 20.2 g | at most 26.0 g | yes |
| Front: rail behind the crush zone holds the front rail's peak | 560 kN | at least 249 kN | yes |
| Front: bending in the rail's step at mean load | 0.65 of strength | at most 1.00 of strength | yes |
| Rear: energy absorbed ahead of the transaxle (need the 80 km/h crash energy) | 160 kJ | at least 150 kJ | yes |
| Side pole: energy absorbed in 330 mm (need the 32 km/h crash energy) | 166 kJ | at least 78 kJ | yes |
| Front: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Front: toe change within 50 mm of travel | 0.06 ° | at most 0.25 ° | yes |
| Front: camber gained in bump, at least | 0.016 °/mm | at least 0.006 °/mm | yes |
| Front: camber gained in bump, at most | 0.016 °/mm | at most 0.030 °/mm | yes |
| Front: half-track change within 50 mm | 7.5 mm | at most 16.0 mm | yes |
| Front: roll center height, at least | 68 mm | at least 20 mm | yes |
| Front: roll center height, at most | 68 mm | at most 190 mm | yes |
| Front: scrub radius | 44 mm | at most 60 mm | yes |
| Front: caster, at least | 5.5 ° | at least 3.0 ° | yes |
| Front: caster, at most | 5.5 ° | at most 9.0 ° | yes |
| Rear: carrier position found over full travel (1 = yes) | 1 | at least 1 | yes |
| Rear: toe change within 50 mm of travel | 0.01 ° | at most 0.25 ° | yes |
| Rear: camber gained in bump, at least | 0.018 °/mm | at least 0.006 °/mm | yes |
| Rear: camber gained in bump, at most | 0.018 °/mm | at most 0.030 °/mm | yes |
| Rear: half-track change within 50 mm | 9.2 mm | at most 16.0 mm | yes |
| Rear: roll center height, at least | 94 mm | at least 20 mm | yes |
| Rear: roll center height, at most | 94 mm | at most 190 mm | yes |
| Front: closest link to the crash rail (upper rear) | 54 mm | at least 8 mm | yes |
| Rear: closest link to the crash rail (toe link) | 16 mm | at least 8 mm | yes |
| Front: rack travel for 35° on the inside wheel | 102 mm | at most 125 mm | yes |
| Front: outside wheel's angle then | 31.3 ° | at most 35.0 ° | yes |
| Front: share of ideal (Ackermann) steering difference | 42 % | at least 20 % | yes |
| Roll at 1 g, springs alone | 1.9 ° | at most 9.0 ° | yes |
| Front: active bar torque for 1° per g | 326 Nm | at most 1,900 Nm | yes |
| Rear: active bar torque for 1° per g | 266 Nm | at most 1,900 Nm | yes |
| Links: lowest safety factor (rear lower rear, 1.2 g cornering, outer wheel) | 19.97 | at least 3.00 | yes |
| Front tire to the crash rail, all steering and travel | 93 mm | at least 15 mm | yes |
| Front pressure for 1.15 g at gross weight | 49 bar | at most 120 bar | yes |
| Rear pressure for the same stop | 64 bar | at most 120 bar | yes |
| Front pressure with hot pads | 59 bar | at most 120 bar | yes |
| Stop from 100 km/h on the rear circuit alone | 98.5 m | at most 168.0 m | yes |
| Deceleration with no electric boost (500 N on the pedal) | 0.72 g | at least 0.25 g | yes |
| Parking force on a 20 % grade | 12.3 kN | at least 4.0 kN | yes |
| Ceramic front disc after one stop from 219 mph | 481 °C | at most 900 °C | yes |
| Ceramic front disc after ten 200 to 100 km/h stops | 392 °C | at most 900 °C | yes |
| Front caliper inside a 20 inch wheel | 236 mm radius | at most 236 mm radius | yes |
| Rear caliper inside a 20 inch wheel | 224 mm radius | at most 236 mm radius | yes |
| Front pad pressure | 1.3 MPa | at most 5.0 MPa | yes |
| Top speed at full engine power, 35 °C: coolant back to the engine | 72 °C | at most 95 °C | yes |
| Race track, average of a lap, 35 °C: coolant back to the engine | 76 °C | at most 95 °C | yes |
| 6 % climb at gross weight, 105 km/h, 43 °C: coolant back to the engine | 59 °C | at most 95 °C | yes |
| Full torque at 3,500 rpm, 120 km/h, 25 °C: charge air | 44 °C | at most 45 °C | yes |
| Coolant pressure loss, radiators and hoses | 61 kPa | at most 100 kPa | yes |
| Center cooler: length, with fan and tanks | 173 mm | at most 200 mm | yes |
| Center cooler: width, with fan and tanks | 620 mm | at most 634 mm | yes |
| Center cooler: height, with fan and tanks | 380 mm | at most 390 mm | yes |
| Front corner cooler: length, with fan and tanks | 344 mm | at most 400 mm | yes |
| Front corner cooler: width, with fan and tanks | 257 mm | at most 325 mm | yes |
| Front corner cooler: height, with fan and tanks | 380 mm | at most 390 mm | yes |
| Side cooler: length, with fan and tanks | 364 mm | at most 430 mm | yes |
| Side cooler: width, with fan and tanks | 259 mm | at most 300 mm | yes |
| Side cooler: height, with fan and tanks | 445 mm | at most 450 mm | yes |

| result | value |
|---|---|
| 0 to 100 km/h | 2.49 s |
| 0 to 100 mph | 4.4 s |
| Quarter mile | 9.5 s at 156 mph |
| Cornering at 100 and 250 km/h | 1.29 g and 1.51 g |
| Downforce at 250 km/h | 398 kg |
| Center of gravity, with driver | 421 mm above the ground, 1489 mm behind the front axle |
| Mass of the safety cell | 292 kg |
| Overall gear ratios | 10.50, 8.10, 6.33, 5.01, 4.02, 3.27, 2.69, 2.25 |

| transaxle gear | ratio | highest input torque | contact stress |
|---|---|---|---|
| 1 | 2.80 | 577 Nm | 1,405 MPa |
| 2 | 2.16 | 749 Nm | 1,381 MPa |
| 3 | 1.69 | 958 Nm | 1,387 MPa |
| 4 | 1.34 | 1000 Nm | 1,291 MPa |
| 5 | 1.07 | 1000 Nm | 1,204 MPa |
| 6 | 0.87 | 1000 Nm | 1,146 MPa |
| 7 | 0.72 | 1000 Nm | 1,110 MPa |
| 8 | 0.60 | 1000 Nm | 1,091 MPa |

| where things land | mm |
|---|---|
| Crank line above the ground (SUV: 470) | 265 |
| Half-shaft line above the ground | 355 |
| Engine, front to back, behind the front axle | 1996 to 2502 |
| End of the transaxle | 3185 |

| mass | kg | behind front axle, mm | above ground, mm |
|---|---|---|---|
| engine, dressed, on a dry sump | 270 | 2250 | 400 |
| transaxle with its motor | 150 | 2860 | 330 |
| front motors, gears and half-shafts | 68 | 0 | 330 |
| inverters, charger and converter, front and rear | 34 | 1300 | 420 |
| battery | 115 | 990 | 260 |
| safety cell and crash structure | 292 | 1250 | 430 |
| body module | 150 | 1350 | 620 |
| doors, glass and lids | 80 | 1250 | 760 |
| suspension and steering | 125 | 1450 | 350 |
| wheels and tires | 92 | 1450 | 358 |
| brakes | 64 | 1250 | 355 |
| cooling, front and side | 48 | 250 | 380 |
| fuel system | 20 | 1750 | 340 |
| exhaust after the catalysts | 28 | 3190 | 520 |
| seats, airbags, trim, air conditioning | 145 | 1050 | 480 |
| wiring, controllers and 12 V battery | 50 | 900 | 420 |
| coolant and other liquids | 24 | 900 | 330 |
| reserve | 35 | 1450 | 450 |
| fuel, 65 L | 48 | 1750 | 340 |

| launch model against a production car | run | published | this model |
|---|---|---|---|
| Porsche Panamera Turbo S E-Hybrid | 0 to 100 km/h | 2.9 | 2.92 |
| Porsche Panamera Turbo S E-Hybrid | 0 to 160 km/h | 6.5 | 6.34 |
| Lamborghini Temerario | 0 to 100 km/h | 2.7 | 2.62 |
| Lamborghini Temerario | 100 to 0 km/h, meters | 32 | 32.1 |
| Ferrari 849 Testarossa | 0 to 100 km/h | 2.3 | 2.50 |
| Ferrari 849 Testarossa | 0 to 200 km/h | 6.35 | 5.84 |

<!-- end of results -->

## How far to trust it

* **Launch times.** The last table tries the model on three production cars. For
  the supercars it is 0.1 s too quick on one and 0.2 s too slow on the other to
  100 km/h, and 0.5 s too quick to 200 km/h. Expect the same errors here.
* **The battery's power** (29 times its capacity) needs special high-power
  cells. The V8 alone gives 650 of
  the 981 hp.
* **Mass** is a list of estimates; only the safety cell's is calculated.
* **Torsional stiffness** just passes, and depends on bolted panels above, below and
  beside the engine.
* **Crash figures** are hand calculations. They choose a starting design and
  don't show that the car is safe.

## Not done

* The transaxle beyond its first sizes, and a patent search on it.
* The dry sump, the exhaust, and the V8's oil supply in long fast corners.
* Body mounting points and rules for brands.
* Air flow: the downforce and drag are goals, not results.
* Offset and side crashes, and fire protection between engine, tank and cabin.

## Sources

* Lamborghini Temerario: [Lamborghini](https://lamborghini.com/en-en/models/temerario),
  [H.R. Owen](https://www.hrowen.co.uk/lamborghini/temerario-range/temerario/) and
  [CarExpert](https://carexpert.com.au/car-news/lamborghini-temerario-says-farewell-v10-hello-twin-turbo-v8-phev), which gives a
  dry weight of 1,630 kg rather than the 1,690 kg most sources list.
* Ferrari 849 Testarossa: [Ferrari](https://www.ferrari.com/en-BH/corporate/articles/849-testarossa) and
  [Sports Car Digest](https://sportscardigest.com/?p=535007).
