# The test engine's cylinder head and cam drive: detailed drawings

Part of the [test engine's drawings](test-engine.md), sheets TE-118 to TE-127.

Status: first issue, for review. **Don't make the head yet.** Three things come
first:

1. The [alloy samples](head-alloy-tests.md) must pass.
2. The [stress and temperature analysis](piston-and-head.md) must be repeated on
   this exact shape. It was made on a simpler one, without the injector, valve
   guides, spring pockets and lash adjusters, and with little margin: 1.52
   against 1.50 required.
3. The valve seats' coating must be proven on samples of the head's alloy.

Files: [`head.toml`](../hardware/test_engine/head.toml) has the sizes,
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
* **Cooling:** a wall inside the head separates the water around the spark plug
  from the rest. Water can only reach it through the four 3.5 mm passages
  between the valves, so they get the flow the analysis assumes. Before this,
  nothing forced water through them.
* **Valve seats** are a copper alloy melted onto the head by laser, not
  pressed-in rings. Rings would cut into those passages.

## Results

<!-- results: written by hardware/test_engine/head.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Head: metal between cooling passages and ports | 1.58 mm | at least 1.50 mm | yes |
| Head: thinnest metal anywhere else | 2.13 mm | at least 2.00 mm | yes |
| Moving parts that share space through a turn of the cams, rollers aside | 0 mm³ | at most 1 mm³ | yes |
| Cam lobes: farthest off the roller's path | 0.002 mm | at most 0.020 mm | yes |
| Cam drive against the engine: shared space | 0 mm³ | at most 1 mm³ | yes |
| Head's coolant: warms by | 7.2 °C | at most 8.0 °C | yes |
| Head's coolant: pressure lost in the passages | 61 kPa | at most 100 kPa | yes |
| Head: pressure under the stud washers | 144 MPa | at most 170 MPa | yes |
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
| Head, printed | 3.43 kg |
| Cam carrier, lid | 1.04, 0.65 kg |
| Camshafts: intake, exhaust | 1.28, 1.28 kg |
| Valves: intake, exhaust without sodium | 51, 37 g |
| Camshafts from the crank's axis (y, z): intake, exhaust | (67.146, 364.892), (-71.146, 363.820) mm |
| Cam lift: intake, exhaust | 5.97, 5.69 mm |
| Head's coolant | 20 L/min, 7 % of it past the passages through the vents |
| Largest torque of both camshafts together | 30 Nm, 34 Nm with the crank's uneven turning |
| Belt | 150 teeth of 8 mm, 20 mm wide; tensioner's center at y 51.1, z 170 mm |

<!-- end of results -->

## What this changed elsewhere

* The moving valve parts are heavier than the V8 model assumed: about 95 and 81 g, not
  78 and 74. The V8's springs still control them.
* The ports leave the head at 20° (intake) and 17° (exhaust), not 22°. The lash
  adjusters needed the room.
* The head is 200 mm wide at the top, against 170 mm in the V8 concept. The
  V8 needs a narrower valve train or more room in the car.
* The front sleeve on the crank became one part with the belt pulley (TE-125).
* The block has four new holes in its front for the belt tensioner (TE-111).

## Limits

* Cylinder pressure needs a spark plug with a built-in sensor. There is no room
  for a separate one.
* The water flow is a pipe formula, not a flow analysis. The outer water space
  may have slow corners.
* Forces assume stiff parts. A real valve train bounces: measure valve motion
  on a motored head before firing the engine.
* The belt's tension limit and the lash adjusters' load limit are typical catalog values.
