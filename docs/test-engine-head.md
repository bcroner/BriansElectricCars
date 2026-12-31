# The test engine's cylinder head and cam drive: detailed drawings

Part of the [test engine's drawings](test-engine.md), sheets TE-118 to TE-127.

Status: for review. The head (TE-118), cam carrier (TE-123) and lid (TE-124) are
now issue B. **Don't make the head yet.** Two things come first:

1. The [alloy samples](head-alloy-tests.md) must pass.
2. The valve seats' coating must be proven on samples of the head's alloy.

The [heat and stress analysis](#heat-and-stress-at-full-power) has now been
made on the head as drawn, held down by its [real studs](test-engine-joint.md).
It passes, after three changes to the shape and gentler clamping.

Files: [`head_fea.py`](../hardware/test_engine/head_fea.py) has the heat and
stress analysis, [`head.toml`](../hardware/test_engine/head.toml) has the sizes,
[`head.py`](../hardware/test_engine/head.py) the parts and checks,
[`valvetrain.py`](../hardware/test_engine/valvetrain.py) the cams, forces and
belt, and [`head_clash.py`](../hardware/test_engine/head_clash.py) the search for
clashes. The cams' full shape is in
[`cam_lobes.csv`](../hardware/test_engine/out/cam_lobes.csv).

## How it works

* **Valves:** two intake and two exhaust, each moved by a roller finger with a
  hydraulic lash adjuster at its outer end. No clearance to set by hand.
* **Camshafts** run in a separate aluminum frame. It goes on after the head is
  bolted down, because it covers the head's four studs. The shafts slide in from
  the front.
* **Cam drive:** a toothed belt in front of the engine. Each cam's pulley can be
  turned ±13° on its hub, which is ±26° at the crank, to try valve timings
  without a hydraulic phaser. The V8 itself still needs a chain and phasers.
* **Cooling, outer space:** 60 L/min enters at the front on the exhaust side,
  runs under the exhaust ports, round the rear, and leaves at the front on the
  intake side. A wall beside the inlet stops it from taking the short way.
* **Cooling, round the spark plug:** a second wall closes this space off. Water
  reaches it only through the four 3.5 mm passages between the valves, another
  20 L/min. That needs 61 kPa between the spaces, so the outer outlet has a
  throttle.
* **Valve seats** are a copper alloy melted onto the head by laser, not
  pressed-in rings. Rings would cut into those passages.

## Results

<!-- results: written by hardware/test_engine/head.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Head: metal between cooling passages and ports | 1.58 mm | at least 1.50 mm | yes |
| Head: thinnest metal anywhere else | 2.03 mm | at least 2.00 mm | yes |
| Moving parts that share space through a turn of the cams, rollers aside | 0 mm³ | at most 1 mm³ | yes |
| Cam lobes: farthest off the roller's path | 0.002 mm | at most 0.020 mm | yes |
| Cam drive against the engine: shared space | 0 mm³ | at most 1 mm³ | yes |
| Head's coolant: warms by | 1.8 °C | at most 8.0 °C | yes |
| Head's coolant: pressure lost in the passages | 61 kPa | at most 100 kPa | yes |
| Head's coolant: slowest stretch of the outer space | 1.7 m/s | at least 1.5 m/s | yes |
| Head: pressure under the stud washers | 124 MPa | at most 170 MPa | yes |
| Valve springs: rate against the one the design needs | 0.1 % | at most 2.0 % | yes |
| Valve springs: gap left before the coils touch, 1 mm of overtravel | 3.7 mm | at least 1.5 mm | yes |
| Valve springs: shear stress against half the wire's strength | 878 MPa | at most 1,025 MPa | yes |
| Valve springs: natural frequency over cam frequency | 10.5 | at least 9.0 | yes |
| Intake valve: spring force over inertia at 7,400 rpm | 1.47 | at least 1.20 | yes |
| Intake valve train: mass at the valve | 95 g | at most 96 g | yes |
| Exhaust valve: spring force over inertia at 7,400 rpm | 1.82 | at least 1.20 | yes |
| Exhaust valve train: mass at the valve | 81 g | at most 83 g | yes |
| Valves to piston, slots at their end and the belt one tooth wrong | 1.3 mm | at least 0.8 mm | yes |
| Cam and roller: contact pressure | 1,232 MPa | at most 1,500 MPa | yes |
| Cam lobes: tightest hollow curve, for the grinding wheel | 37.1 mm | at least 35.0 mm | yes |
| Follower: sliding on the valve's tip | 0.44 mm | at most 0.60 mm | yes |
| Lash adjusters: load | 1,210 N | at most 2,500 N | yes |
| Belt: strands off tangent to the pulleys | 0.0000 mm | at most 0.0010 mm | yes |
| Belt: tension on the tight side | 907 N | at most 1,700 N | yes |
| Belt: fewest teeth in mesh on a pulley | 11.2 | at least 6.0 | yes |
| Crank pulley: grip of its bolt over the drive's torque | 17.6 | at least 3.0 | yes |
| Camshaft nose: bending stress from the belt, stress factor 2.5 | 87 MPa | at most 250 MPa | yes |
| Front cam bearing: pressure from the belt | 2.0 MPa | at most 5.0 MPa | yes |

| result | value |
|---|---|
| Head, printed | 3.44 kg |
| Cam carrier, lid | 1.15, 0.67 kg |
| Camshafts: intake, exhaust | 1.28, 1.28 kg |
| Valves: intake, exhaust without sodium | 51, 37 g |
| Camshafts from the crank's axis (y, z): intake, exhaust | (67.146, 364.892), (-71.146, 363.820) mm |
| Cam lift: intake, exhaust | 5.97, 5.69 mm |
| Head's coolant | 60 L/min through the outer space; 20 L/min to the inner one, 7 % of it past the passages through the vents |
| Largest torque of both camshafts together | 30 Nm, 34 Nm with the crank's uneven turning |
| Belt | 150 teeth of 8 mm, 20 mm wide; tensioner's center at y 51.1, z 170 mm |

<!-- end of results -->

## Heat and stress at full power

![Temperatures of the head](../hardware/test_engine/out/head_temperature.png)

Left: the chamber and gasket face from below, rear half. Right: the cut through
the middle, with the exhaust side on the left.

The analysis changed the head in three places:

* **Water stood nearly still in the outer space.** It would have boiled hard under
  the exhaust ports. Now it has one way round, at 1.7 m/s or more.
* **The metal outside the cam carrier's bolts was too thin,** 3 mm. The head's top
  is now 206 mm wide, not 200, and that edge is 6 mm.
* **The exhaust side's oil bore left 0.1 mm of metal to the outside** at its thread.
  The check for thin walls had left this bore out. It now has a boss around it,
  and the check includes it.

**This head's top doesn't suit the V8 yet.** With neighbors on both sides it
can't bend freely, and the fatigue safety between the intake ports' roof and the
spring pockets falls to about 1.1. Near the chamber it falls to about 1.3. The
test engine's head stands alone and isn't affected. The V8's own head needs more
metal in both places.

**The margin near the chamber is thin:** 1.51 against 1.50. An earlier issue of this
page said 1.96, because it left out the force of the studs, which bends the head.


<!-- results: written by hardware/test_engine/head_fea.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Hottest metal on the flame face | 226 °C | at most 250 °C | yes |
| Hottest metal anywhere, in the exhaust ports' walls | 229 °C | at most 250 °C | yes |
| Fatigue safety around the chamber, if the alloy proves its listed strength | 1.51 | at least 1.50 | yes |
| Fatigue safety in the rest of the head | 1.62 | at least 1.50 | yes |
| Local strain, cold to full load | 0.29 % | at most 0.40 % | yes |
| Heat in against heat out | 0.000 % | at most 0.100 % | yes |
| Gasket: lowest pressure anywhere round the bore at peak gas pressure | 97 MPa | at least 26 MPa | yes |
| Force on the joint against studs less gas | 0.37 % | at most 1.00 % | yes |
| Stud forces and head bending against those joint.py uses | 0.2 % | at most 3.0 % | yes |
| Block under the gasket: stiffness off the value in joint.toml | 0.2 % | at most 3.0 % | yes |
| Heat the water must carry under the ports, worst 20 mm²; steam blankets the wall above the limit | 1.32 MW/m² | at most 1.61 MW/m² | yes |

| each stud and the gasket | studs, exhaust side, kN | studs, intake side, kN | gasket ring, kN | its pressure, lowest to highest, MPa |
|---|---|---|---|---|
| cold, just tightened | 52.5 | 52.0 | 209 | 138 to 164 |
| full power soon after a cold start | 66.6 | 62.5 | 259 | 159 to 222 |
| full power, warm | 60.4 | 56.4 | 234 | 143 to 203 |
| the same, at peak gas pressure | 62.0 | 57.9 | 167 | 97 to 153 |

| the water's side | value |
|---|---|
| heat asked for by the worst 20, 100 and 300 mm², outer space | 1.3, 1.2, 1.0 MW/m² |
| the same round the plug, where the four jets strike | 1.4, 1.0, 0.6 MW/m² |
| steam blankets a wall at, with the drawn speed, half and a quarter of it | 2.1, 1.6, 1.2 MW/m² |
| if steam stays wherever more than 1.5 MW/m² is asked: area, flame face | 78 mm², 229 °C |

| case | hottest metal, °C | fatigue safety, chamber | fatigue safety, rest | strain, % |
|---|---|---|---|---|
| **rear half** | 225 | 1.58 | 1.63 | 0.29 |
| **front half** | 226 | 1.51 | 1.62 | 0.28 |
| rear half, coarse mesh | 226 | 1.63 | 1.68 | 0.27 |
| same, water boils more easily | 218 | 1.66 | 1.70 | 0.26 |
| same, water as the simple model assumed | 234 | 1.61 | 1.67 | 0.31 |
| the same head in a V8's row of four, coarse mesh | 227 | 1.34 | 1.07 | 0.24 |

| also computed | value |
|---|---|
| elements, fine and coarse | 83,412, 51,759 |
| heat from the gas through this head | 5.7 kW |
| gas force lifting the head | 72.7 kN; 75.5 kN on the full bore, less the plug's and injector's holes |

<!-- end of results -->

## What this changed elsewhere

* The moving valve parts are heavier than the V8 model assumed: about 95 and 81 g, not
  78 and 74. The V8's springs still control them.
* The ports leave the head at 20° (intake) and 17° (exhaust), not 22°. The lash
  adjusters needed the room.
* The head is 206 mm wide at the top, against 170 mm in the V8 concept. The
  V8 needs a narrower valve train or more room in the car.
* The front sleeve on the crank became one part with the belt pulley (TE-125).
* The block has four new holes in its front for the belt tensioner (TE-111).

## Limits

* Cylinder pressure needs a spark plug with a built-in sensor. There is no room
  for a separate one.
* The water flow is a pipe formula, not a flow analysis. Slow corners would boil
  first: at a quarter of the drawn speed the hottest spot under the ports would
  no longer be safe. Flow a clear model of the water space, or run a flow
  analysis, before printing.
* The flux at which steam blankets the wall comes from a
  [2025 fit to tests of water and glycol](https://www.sciencedirect.com/science/article/pii/S2451904925010662)
  at 0.2 to 0.8 m/s in flat channels, with its least favorable mixture factor and half
  the drawn speed. It is an estimate for this shape.
* Studs that pull harder than drawn use up the margin near the chamber. Tighten
  them only as [TE-128](test-engine-joint.md) says.
* The analysis leaves out the pressed-in guides, the springs' and adjusters'
  forces, printing stresses, yielding and creep.
* The alloy's strength when hot is still a requirement, not a measurement.
* Forces assume stiff parts. A real valve train bounces: measure valve motion
  on a motored head before firing the engine.
* The belt's tension limit and the lash adjusters' load limit are typical catalog values.
