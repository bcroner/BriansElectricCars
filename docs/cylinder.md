# One cylinder of the open V8, and its test engine

Stage E1 of the [powertrain plan](powertrain-plan.md): the ports, valves,
cams, chamber, piston and cooling of one cylinder, and a single-cylinder engine
to test them.

Status: concept. Calculated and drawn, not built. The ports haven't been
flow-tested, and there is no 3D flow analysis yet. The piston and head have a
[temperature and stress analysis](piston-and-head.md).

![The test engine, cut open](../hardware/engine_v8/out/test_engine.png)

Files: [`cylinder.toml`](../hardware/engine_v8/cylinder.toml),
[`cylinder.py`](../hardware/engine_v8/cylinder.py),
[`cylinder_cad.py`](../hardware/engine_v8/cylinder_cad.py) and
[`test_engine.step`](../hardware/engine_v8/out/test_engine.step).

## What this adds to the V8 concept

The [V8 model](engine.md) assumed how well a cylinder fills and how hot its
charge is. This one computes both, valve by valve, over the whole cycle. The
charge turns out hotter, which makes knock worse, and so does the hot surface of
a [steel piston](piston-and-head.md). **The V8 now makes 820 Nm from 3,500 rpm,
not 900 Nm from 3,000.** The electric motors can fill in at low speed.

## Checked against a real engine

The Mercedes-AMG M177 in the GT 63 S is close to this design: 4.0 L, the same
8.6 compression ratio, and
[900 Nm from 2,500 to 4,500 rpm](https://www.auto-data.net/en/mercedes-benz-amg-gt-4-door-coupe-x290-63-s-v8-639hp-4matic-mct-32838).
Given that engine's bore, stroke and compression, the model reaches its
published torque and power without knock.

The knock formula was tuned for this. Untuned, the model reached the
published torque only with an implausibly hot turbine (about 1,140 °C), so its
ignition delay is multiplied by 1.4. That is a calibration to one engine whose
real spark timing and temperatures aren't published. The model also treats the
fuel as 3 octane better than its rating, because
[boosted engines are known to behave that way](https://saemobilus.sae.org/content/2012-01-1634).

## Results

<!-- results: written by hardware/engine_v8/cylinder.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Benchmark: published points of the M177 reached without knock | 4 of 4 | at least 4 of 4 | yes |
| Target points reached without modelled knock | 8 of 8 | at least 8 of 8 | yes |
| Turbine inlet temperature | 1,029 °C | at most 1,030 °C | yes |
| Highest cylinder pressure | 114 bar | at most 130 bar | yes |
| Compressor pressure ratio | 2.42 | at most 3.00 | yes |
| Thinnest metal between valves | 4.0 mm | at least 4.0 mm | yes |
| Valve head to cylinder wall | 1.2 mm | at least 1.0 mm | yes |
| Spark plug thread to valve seat | 2.9 mm | at least 2.0 mm | yes |
| Piston bowl volume that gives the compression ratio | 14.9 cm³ | at least 0.0 cm³ | yes |
| Intake valve to piston, cam fully advanced | 3.4 mm | at least 1.5 mm | yes |
| Exhaust valve to piston, cam at base timing | 6.2 mm | at least 1.5 mm | yes |
| Intake spring force over valve inertia at 7,400 rpm | 1.45 | at least 1.20 | yes |
| Exhaust spring force over valve inertia at 7,400 rpm | 1.77 | at least 1.20 | yes |
| Piston pin pressure, small end | 131 MPa | at most 160 MPa | yes |
| Piston pin pressure, bosses | 109 MPa | at most 160 MPa | yes |
| Test engine: shaking force left after the balance shafts, 7,000 rpm | 150 N | at most 300 N | yes |
| Test engine: air supply needed | 54 g/s | at most 100 g/s | yes |
| Test engine: air pressure needed | 2.54 bar | at most 3.40 bar | yes |
| Test engine: brake power to absorb | 61 kW | at most 90 kW | yes |
| Test engine: brake torque to absorb | 102 Nm | at most 160 Nm | yes |

| rpm | V8 torque, Nm | intake, bar abs. | exhaust, bar abs. | intake cam | 50 % burned, ° after TDC | peak pressure, bar | gross work + pumping, bar | exhaust gas left behind | turbine inlet, °C | g/kWh |
|---|---|---|---|---|---|---|---|---|---|---|
| 1,500 | 450 | 1.29 | 1.25 | -30° | 19 | 59 | 15.1 | 4.1 % | 911 | 232 |
| 2,000 | 680 | 1.87 | 1.52 | -30° | 25 | 73 | 22.6 | 3.1 % | 1023 | 229 |
| 3,000 | 775 | 2.07 | 1.65 | -30° | 22 | 88 | 25.8 | 3.4 % | 1022 | 220 |
| 3,500 | 820 | 2.19 | 1.72 | -30° | 21 | 94 | 27.3 | 3.5 % | 1029 | 218 |
| 4,000 | 820 | 2.19 | 1.75 | -30° | 19 | 98 | 27.4 | 3.7 % | 1022 | 217 |
| 5,000 | 820 | 2.24 | 1.82 | -30° | 15 | 106 | 27.6 | 4.1 % | 1015 | 215 |
| 6,000 | 772 | 2.21 | 1.87 | -30° | 12 | 111 | 26.3 | 4.7 % | 1003 | 225 |
| 6,500 | 713 | 2.11 | 1.83 | -30° | 8 | 114 | 24.6 | 5.1 % | 986 | 235 |

| benchmark: Mercedes-AMG M177, GT 63 S, rpm | V8 torque, Nm | intake, bar abs. | exhaust, bar abs. | intake cam | 50 % burned, ° after TDC | peak pressure, bar | gross work + pumping, bar | exhaust gas left behind | turbine inlet, °C | g/kWh |
|---|---|---|---|---|---|---|---|---|---|---|
| 2,500 | 900 | 2.43 | 1.80 | -30° | 27 | 89 | 29.7 | 3.0 % | 1050 | 228 |
| 4,500 | 900 | 2.42 | 1.92 | -30° | 19 | 107 | 30.2 | 3.9 % | 1011 | 217 |
| 5,500 | 816 | 2.27 | 1.91 | -30° | 13 | 111 | 27.8 | 4.6 % | 986 | 217 |
| 6,500 | 690 | 2.05 | 1.81 | -30° | 7 | 112 | 24.1 | 5.3 % | 959 | 237 |

| what could go wrong, at 3,000 rpm | highest torque without knock or an overheated turbine |
|---|---|
| as designed | 788 Nm |
| knock formula not calibrated | 630 Nm |
| fuel 2 octane worse | 750 Nm |
| charge air 15 °C hotter | 690 Nm |

| result | value |
|---|---|
| Chamber volume: roof, gasket and squish, pockets, piston bowl | 35.5, 10.5, 4.9, 14.9 cm³ |
| Hottest heat flux into the head | 1.9 MW/m² |
| Balance shafts, each: at crank speed, at twice crank speed | 613 g and 45 g at 34 mm |

<!-- end of results -->

**The spread in "what could go wrong" is the point of the test engine.** If the
calibration is wrong, torque at 3,000 rpm falls by about 160 Nm.

The model is probably optimistic on fuel. As a rough guess, expect 5 to 15 %
more than it predicts. The benchmark engine also runs hotter in the model
(1,055 °C) than the limit set here.

## Design

| | |
|---|---|
| chamber | pent roof, 15° each side, central spark plug, side direct injector at 350 bar |
| valves | intake 2 x 34 mm, exhaust 2 x 28.5 mm, sodium filled |
| cams | intake 240° and 10.5 mm, exhaust 244° and 10 mm, both on 50° phasers, roller finger followers |
| piston | forged steel with an oil gallery and jet, 0.3 mm ceramic on the crown, 14.9 cm³ bowl, 23 mm coated pin |
| head cooling | 5.5 mm fire deck, 3.5 mm passages between the valves, coolant to the head first |

## The test engine

The cylinder is full size with its own crankcase, flywheel and four balance
shafts: two at crank speed and two at twice crank speed. Shop air replaces the
turbochargers, and a valve in the exhaust sets the back pressure they would
make. It has [detailed drawings](test-engine.md), apart from the test stand, belt guard,
sensors and the flywheel's containment.

It needs: 3.4 bar dry air at 100 g/s, heated to between 30 and 70 °C; a
dynamometer for 90 kW and 160 Nm; a cylinder pressure sensor sampled every 0.1°;
exhaust temperature, oxygen and fuel flow; thermocouples in the head bridge
and liner; and temperature plugs in the piston.

| step | test | go on when |
|---|---|---|
| T0 | [samples of the head alloy](head-alloy-tests.md), before a head is made | hot strength, fatigue and heat conduction reach the listed values |
| T1 | port flow bench, before any firing | flow coefficient at least 0.68 at full lift |
| T2 | motored, up to 7,000 rpm | valves follow the cams; compression pressure matches the model within 3 % |
| T3 | 2,000 rpm, light load | stable running; heat release measured |
| T4 | the table's points at matching intake and exhaust pressure | knock-limited timing within 3° of the model |
| T5 | **3,500 to 5,000 rpm at 102 Nm brake** | **held for an hour on 91 AKI without knock, below 1,030 °C at the V8's turbine inlet (see below), 250 °C bridge metal and 480 °C piston crown** |
| T6 | repeat T5 with 60 °C air and with 2 octane worse fuel | margin known |

A single-cylinder engine has more friction for its size than the V8, so tests
match the gross work and pumping column, and T5's brake torque is corrected for
measured friction.

**Exhaust temperature:** the test engine's thermocouples sit in a short, wrapped pipe.
There the gas should read about 1,050 to 1,080 °C when this model says 1,010 to
1,030 °C for the V8's turbine, because the model assumes 90 °C lost in the V8's ports and
manifolds. That loss has not been measured. If the V8 loses less, its turbines run too hot
at full torque. See the [test engine's exhaust](test-engine-gas.md#what-it-means-for-the-v8).

If T5 fails, the choices are less torque, a lower compression ratio, cooler
charge air, or water injection.

**Safety:** a boosted engine test needs a proper test cell with fuel shut-off,
fire suppression, ventilation and guarding, run by people trained for it.
