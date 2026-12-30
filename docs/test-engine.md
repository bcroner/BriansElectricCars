# The single-cylinder test engine: detailed drawings

Stage E2 of the [powertrain plan](powertrain-plan.md). It tests one cylinder of
the V8, mostly for knock ([test plan](cylinder.md#the-test-engine)).

Status: **first eight drawings, issue A, for review.** They are not approved for
manufacture. A qualified engine designer has to check them first, and the
engine can't be built yet: the parts listed below aren't drawn.

**[All eight drawings (PDF)](../hardware/test_engine/out/test_engine_drawings.pdf)**,
with 3D models in [`out/`](../hardware/test_engine/out/). Sizes come from
[`parts.toml`](../hardware/test_engine/parts.toml), and
[`parts.py`](../hardware/test_engine/parts.py) checks them.

## Drawn

| drawing | part |
|---|---|
| TE-101 | piston |
| TE-102 | piston pin |
| TE-103 | cylinder liner |
| TE-104 | connecting rod with cap |
| TE-105 | crankshaft |
| TE-106 | first-order balance shaft, 2 needed |
| TE-107 | second-order balance shaft, 2 needed |
| TE-108 | flywheel |

## Not drawn yet

In the order to draw them:

1. crankcase, bearing caps and cylinder block, with the balance shafts' gears
2. cylinder head: castings or prints wait for the [alloy samples](head-alloy-tests.md), so draw it but don't make it
3. valves, seats, guides, springs, followers, camshafts and cam drive
4. head bolts and gaskets
5. oil and water circuits, piston cooling jet
6. intake, exhaust and back-pressure valve
7. sensors, test stand and the flywheel's containment

Bought in: rings, bearing shells, roller bearings, circlips, bolts, seals, spark
plug, injector and pump.

## What changed while drawing

* **The V8's rod is 0.80 kg with shells and bolts, not 0.60.** The first figure was too light for a
  strong enough rod. The V8 still passes all its checks.
* The test engine's crank pin is 26 mm between the webs. The V8's two rods share
  a pin with less room than its R3 fillets need, so the V8's crank needs
  another look when it is detailed.
* The flywheel grew to 400 mm. The earlier layout's was far too light.

## Checks

<!-- results: written by hardware/test_engine/parts.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Piston pin: bending stress at 130 bar | 486 MPa | at most 550 MPa | yes |
| Piston, pin and rings: mass, as the engine model assumes | 0.728 kg | at most 0.735 kg | yes |
| Rod: mass with shells and bolts, as the engine model assumes | 0.803 kg | at most 0.820 kg | yes |
| Rod shank: compression, safety against yield | 3.33 | at least 1.80 | yes |
| Rod shank: fatigue safety | 1.53 | at least 1.50 | yes |
| Rod: buckling sideways, safety | 30.4 | at least 5.0 | yes |
| Rod bolts: clamping over the force that opens the cap | 1.82 | at least 1.50 | yes |
| Rod: metal outside each bolt hole | 1.4 mm | at least 1.3 mm | yes |
| Rod: metal between bolt hole and bearing housing | 1.9 mm | at least 1.5 mm | yes |
| Rod: half width at the big end, to pass through the bore | 41.5 mm | at most 42.0 mm | yes |
| Rod cap: fatigue safety in bending | 1.58 | at least 1.50 | yes |
| Rod small end: fatigue safety | 1.73 | at least 1.50 | yes |
| Crank: straight journal beyond each bearing's width | 1.0 mm | at least 0.5 mm | yes |
| Crank: fatigue safety at the pin fillet | 1.34 | at least 1.30 | yes |
| Crank: bearing pressure, big end | 71 MPa | at most 100 MPa | yes |
| Crank: bearing pressure, mains | 19 MPa | at most 100 MPa | yes |
| Crank: unbalance left with the rod on the pin | 61 g mm | at most 1,000 g mm | yes |
| Crank flange: friction grip over the largest gas torque | 1.30 | at least 1.20 | yes |
| Counterweight to piston skirt, bottom dead center | 9.0 mm | at least 3.0 mm | yes |
| Liner: fatigue safety under gas pressure | 1.76 | at least 1.50 | yes |
| First-order shaft: bearing life at 7,000 engine rpm | 571 h | at least 500 h | yes |
| First-order shaft: bearing speed | 7,000 rpm | at most 15,000 rpm | yes |
| First-order shaft: bending stress, times 2 for the shoulder | 106 MPa | at most 350 MPa | yes |
| Second-order shaft: bearing life at 7,000 engine rpm | 10,717 h | at least 500 h | yes |
| Second-order shaft: bearing speed | 14,000 rpm | at most 19,000 rpm | yes |
| Second-order shaft: bending stress, times 2 for the shoulder | 70 MPa | at most 350 MPa | yes |
| Flywheel: inertia | 0.89 kg m² | at least 0.85 kg m² | yes |
| Flywheel: stress at the bore, 25 % over top speed | 366 MPa | at most 550 MPa | yes |

| part | mass, kg |
|---|---|
| piston | 0.565 |
| piston pin | 0.133 |
| rod, with cap, without shells and bolts | 0.728 |
| crankshaft | 10.9 |
| liner | 1.45 |
| flywheel | 40.9 |

| balance shaft | mass times radius, g mm | weight width, mm | force at 7,000 engine rpm, kN |
|---|---|---|---|
| First-order shaft | 20,855 | 49.6 | 11.2 |
| Second-order shaft | 1,515 | 6.5 | 3.3 |

| also solved | value |
|---|---|
| crank counterweight, half angle | 67.6° |

<!-- end of results -->

The checks use beam formulas with published stress factors, at the largest gas
pressure and at overspeed. They don't replace stress analysis of the rod and
crank, torsional vibration of the crank with the dynamometer, or the bearing
maker's own calculation. Bearing ratings are typical catalog values.

**Safety:** the flywheel stores about 240 kJ at 7,000 rpm. Run it only inside a
rated containment, in a proper test cell, with trained people.
