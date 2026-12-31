# The test engine's stand, flywheel enclosure, belt guard and sensors

Part of the [test engine's drawings](test-engine.md), sheets TE-142 to TE-150.

Status: for review, not approved for manufacture. Everything here is calculated.
Nothing has been measured. **The flywheel enclosure is not proven.** See below.

Files: [`stand.toml`](../hardware/test_engine/stand.toml) has the sizes and assumptions,
[`stand.py`](../hardware/test_engine/stand.py) the parts and checks.

| drawing | part |
|---|---|
| TE-142 | test stand, arrangement and order of assembly |
| TE-143 | flywheel enclosure: ring and assembly |
| TE-144 | flywheel enclosure: front and rear plate |
| TE-145 | engine brackets |
| TE-146 | belt guard |
| TE-147 | shaft to the dynamometer and its guard |
| TE-148 | stand for the exhaust tank, saddles for the intake tank |
| TE-149 | bracket for the crank angle encoder |
| TE-150 | sensors, and what stops the engine |

## The flywheel enclosure

* **What it has to stop:** a flywheel that breaks into three pieces at 9,250 rpm, 1.25 times the
  overspeed trip. That is 419 kJ, about 75 % more than it holds at 7,000 rpm.
* **How:** a one-piece ring of soft, tough steel, 43 mm thick. It catches the pieces by
  stretching. So it has no weld and no hole, and it lies loose between two plates. Tie rods stand
  outside it. A harder steel would crack instead of stretching.
* **How it was sized:** two ways. Hagg and Sankey's method (1974) takes the first blow and the
  stretching after it. NASA's burst tests with steel rings
  ([NTRS 19780002134](https://ntrs.nasa.gov/citations/19780002134)) give the energy each
  kilogram of ring stopped. We used the figure from the large rotor, the less favorable one.
* **What that is worth:** the first blow has only the margin asked for, 1.5. The method's constants
  come from other rotors, and the size of a piece's first contact is assumed. NASA's rotors were turbine
  discs, not a thick steel flywheel.

**Before the engine runs above 3,000 rpm,** this flywheel has to be burst in this ring in a spin
pit, or a specialist has to check an impact simulation of it. The test house then has to accept it.
Nobody may be in the cell while the engine turns, whatever the test shows. The enclosure
does nothing against a broken rod or crankcase: that is the cell's job.

## The rest

* **Bed:** bought cast iron with T-slots, about 4.3 t, on air springs. The crank sits 380 mm above it.
* **Engine brackets:** two, with ribs. The sump carries no load. Tap-test the engine
  on them before firing.
* **Shaft:** bought, with soft rubber elements. Its twisting resonance lies at about 1,010 rpm, below
  the lowest test speed of 1,500 rpm. Motor quickly through it without fuel.
* **Belt guard:** a sheet-steel hood on a back plate. It opens only with a tool, and an open hood stops
  the engine.
* **Stop chain:** speed, lost load, doors, guards, buttons, fire and gas cut the fuel by hard wiring,
  without software. If the load is lost at full torque and fuel stops within 0.15 s, the engine stays under
  7,900 rpm.
* **Sensors:** TE-150 lists what each one measures, how well, and at what value it stops the engine.

## Results

<!-- results: written by hardware/test_engine/stand.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Ring against NASA's burst tests: energy it can stop over the flywheel's | 1.89 | at least 1.50 | yes |
| Ring, first blow: energy to punch through over a piece's | 1.5 | at least 1.5 | yes |
| Ring, then stretching: energy it takes over what is left | 3.1 | at least 1.5 | yes |
| Ring reaches past the flywheel, front | 19 mm | at least 15 mm | yes |
| Ring reaches past the flywheel, rear | 35 mm | at least 23 mm | yes |
| Hole in the rear plate, against a flywheel that comes off whole | 250 mm | at most 280 mm | yes |
| Load lost at full torque: highest speed, share of the burst speed | 85 % | at most 90 % | yes |
| Enclosure's feet: grip over 10 g on flywheel and ring | 10.9 | at least 5.0 | yes |
| Engine brackets: grip of their 12 screws over the firing's twist | 5.6 | at least 4.0 | yes |
| Engine swaying on its brackets, over twice the crank's speed at 7,000 rpm | 1.4 | at least 1.3 | yes |
| Shaft to the dynamometer: twisting frequency, share of the lowest firing order's at 1,500 rpm | 67 % | at most 71 % | yes |
| Shaft: twist at full torque | 24 ° | at most 28 ° | yes |
| Shaft: bending frequency over its speed at the trip | 11.4 | at least 3.0 | yes |
| Bed on its air springs, share of the lowest firing order's frequency | 20 % | at most 33 % | yes |
| Encoder bracket: frequency over twice the crank's at 7,000 rpm | 1.7 | at least 1.5 | yes |
| Closest to anything that turns (belt guard back, intake cam hub) | 3.0 mm | at least 2.5 mm | yes |
| Closest standing parts (engine mount, sump) | 1.0 mm | at least 0.9 mm | yes |
| Parts that touch: shared space | 0 mm³ | at most 5 mm³ | yes |

| burst that the ring is sized for | value |
|---|---|
| speed | 9,250 rpm: 1.25 times the overspeed trip |
| energy in the flywheel | 419 kJ, of which 240 kJ flies outward |
| pieces | 3 of 13.6 kg at 108 m/s |
| ring | 60 kg; 54 kg of it counted |
| energy at the trip itself | 268 kJ |

| part | mass, kg |
|---|---|
| containment ring | 60.1 |
| enclosure front plate | 20.7 |
| enclosure rear plate | 38.7 |
| engine mount | 21.6 |
| belt guard hood | 3.7 |
| belt guard back | 1.4 |
| encoder bracket | 2.5 |
| exhaust tank stand | 47.5 |
| intake tank saddle | 12.0 |
| shaft guard | 31.3 |

| also computed | value |
|---|---|
| twisting frequency of the shaft line | 8.4 Hz |
| engine on its brackets | 338 Hz |
| encoder bracket | 395 Hz |
| highest speed if the load is lost | 7,885 rpm |
| crank above the bed, bed above the floor | 380 mm, about 700 mm |

<!-- end of results -->

"Lowest firing order" is half the crank's speed: a four-stroke cylinder fires every second turn.

## What is not covered

* Impact simulation of the enclosure, and a flywheel that breaks in two or in many pieces.
* Vibration of the whole stand, and of crank, flywheel and dynamometer together with the real
  dynamometer's data. The engine's middle of mass and inertia are estimates.
* Strength of the stands under a knock or a dropped load, and of the welds.
* The cell itself: walls, fire system, ventilation, fuel supply and its risk assessment.
* Holes for the thermocouples in liner, block and bearing caps, holders for the speed pickups, and the
  adapter between crank and encoder.
