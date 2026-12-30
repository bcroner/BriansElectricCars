# Building the V8 and gearbox from scratch

The base uses its own engine and gearbox, designed here and free for anyone.
This is the order of work. Each stage ends in a test, and the next stage
doesn't start its large spending until that test is passed.

"From scratch" means this project's own design for the engine, gearbox,
motor and their control software. Standard components with published
specifications, such as bearings, seals, fasteners, sensors, spark plugs, chips
and turbocharger cartridges, are still bought.

## Engine

| stage | what is made | passed when |
|---|---|---|
| E1 | detailed design of one cylinder: ports, chamber, piston, cams, cooling ([first pass done](cylinder.md), [piston and head stress done](piston-and-head.md)) | flow and stress simulations support the [concept](engine.md) |
| E2 | **single-cylinder test engine** ([alloy samples ready to order](head-alloy-tests.md), [first drawings](test-engine.md)) | it holds the V8's full load per cylinder on 91 AKI fuel without knock, inside the pressure and exhaust temperature limits |
| E3 | full V8 design: block, heads, crank, oil and water circuits, torsional vibration | independent design review; no open safety-critical item |
| E4 | first V8s on a test bed, with open control software | 485 kW and 820 Nm measured; heat and fuel inside the [powertrain interface](powertrain-interface.md) |
| E5 | durability and emissions engines | full-load endurance completed; emissions on target with aged catalysts |

E2 comes first because knock is the concept's largest doubt. If it fails, the
torque target, compression ratio or displacement changes while only one
cylinder has been paid for.

## Gearbox

| stage | what is made | passed when |
|---|---|---|
| G1 | **patent search on the [gear layout](gearbox.md)** | a patent attorney reports freedom to operate, or a different layout is chosen |
| G2 | full layout: shafts, drums, bearings, hydraulics, case | it can be assembled on paper; gear ratings to ISO 6336 |
| G3 | gear and clutch rigs | gears and the most loaded clutch survive 1,050 Nm duty |
| G4 | complete gearbox with motor on a rig | all shifts are clean, including 3 to 4, and it reverses on the motor |
| G5 | durability gearboxes | full-life test completed and stripped down without damage |

## Together

| stage | what is made | passed when |
|---|---|---|
| P1 | V8 and gearbox on one test bed | combined 634 kW and 1,050 Nm; every fault in the control interface handled safely |
| P2 | powertrain in a test vehicle on closed ground | cooling, mounts and front-drive clearance confirmed |
| P3 | certification vehicles | EPA certificate and CARB executive order issued |

## What can start now

E1, G1 and G2 need people and software, not a factory. Contributions that
would help most:

* 3D flow and combustion simulation of the [cylinder](cylinder.md), and finite-element stress and temperature of its head and piston
* a flow bench test of a 3D-printed port
* crankshaft torsional vibration
* gearbox shaft, drum and bearing layout
* a patent attorney willing to review the gear layout
