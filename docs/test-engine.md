# The single-cylinder test engine: detailed drawings

Stage E2 of the [powertrain plan](powertrain-plan.md). It tests one cylinder of
the V8, mostly for knock ([test plan](cylinder.md#the-test-engine)).

Status: **50 drawings and a general arrangement, for review.** They are not
approved for manufacture. A qualified engine designer has to check them first,
and its flywheel enclosure has to pass a burst test before it runs fast.

**[All drawings (PDF)](../hardware/test_engine/out/test_engine_drawings.pdf)**,
with 3D models in [`out/`](../hardware/test_engine/out/). Sizes come from
[`parts.toml`](../hardware/test_engine/parts.toml) (moving parts) and
[`housing.toml`](../hardware/test_engine/housing.toml) (standing parts and gears).
[`parts.py`](../hardware/test_engine/parts.py) and
[`housing.py`](../hardware/test_engine/housing.py) check them.

## Drawn

| drawing | part | drawing | part |
|---|---|---|---|
| TE-100 | general arrangement, parts list | TE-109 | crankcase, 2 sheets |
| TE-101 | piston | TE-110 | main bearing caps |
| TE-102 | piston pin | TE-111 | cylinder block |
| TE-103 | cylinder liner | TE-112 | balance shaft gears, set of 8 |
| TE-104 | connecting rod with cap | TE-113 | idler spindles, spacers, thrust washers |
| TE-105 | crankshaft | TE-114 | front cover |
| TE-106 | first-order balance shafts | TE-115 | rear cover |
| TE-107 | second-order balance shafts | TE-116 | rear bearing housings |
| TE-108 | flywheel | TE-117 | sump |

The [cylinder head, valves and cam drive](test-engine-head.md) have their own page:

| drawing | part | drawing | part |
|---|---|---|---|
| TE-118 | cylinder head, 3 sheets | TE-123 | cam carrier |
| TE-119 | valves | TE-124 | cam lid, end plates, spark plug tube |
| TE-120 | valve guide, spring, retainer, keepers | TE-125 | crank pulley |
| TE-121 | roller finger follower | TE-126 | cam pulley and hub |
| TE-122 | camshafts | TE-127 | belt drive and tensioner bracket |

So do the [head studs and gaskets](test-engine-joint.md): TE-128 studs, nuts and
sleeves, TE-129 head gasket, TE-130 lid gasket and what seals each joint.

The [oil and water circuits](test-engine-fluids.md) are TE-131 to TE-134: oil
circuit, piston cooling jet, oil manifold and water circuits.

The [intake, exhaust and back-pressure valve](test-engine-gas.md) are TE-135 to TE-141.

The [test stand](test-engine-stand.md) is TE-142 to TE-150: flywheel enclosure, engine
brackets, belt guard, shaft, stands for both tanks, encoder bracket, sensors and stop chain.

## Not drawn yet

Small things: the holes and sleeves for the thermocouples in liner, block and bearing caps, the
holders of the speed pickups, and an adapter from the crank's nose to the encoder you buy.

Bought in: rings, bearing shells (65 x 70 x 30 and 56 x 60 x 19), roller bearings
(NUP and NU 205 and 204, two of each), six 61904 ball bearings, oil seals
(55 x 72 x 8 and 115 x 140 x 12), snap rings, O-rings, bolts, spark
plug with pressure sensor, injector, pumps, timing belt and tensioner, lash
adjusters, valve springs, valve stem seals, two cam seals (30 x 42 x 7), exhaust bellows,
burst disc, relief valve, the actuator of the back-pressure valve, the bed, dynamometer, shaft
with rubber elements, encoder and all sensors.

## How it goes together

* The crank hangs in an iron crankcase under two bolted caps, pressed into slots
  so that they can't move sideways. Four long studs hold head and block to the
  crankcase, so firing loads run through iron in compression.
* One set of straight gears at the front turns the four balance shafts. All
  gears lie in one plane. The two shafts of each pair turn opposite ways, so
  their side forces cancel.
* The balance shafts come out through the rear wall, weight and all, when the
  flywheel and the bearing housings are off.
* Block and head have separate coolant circuits, so each one's heat can be
  measured.

## What changed while drawing

* **TE-118, cylinder head, is now issue C:** the screws for the intake and exhaust flanges
  moved outward, and the intake face is flat up to 76 mm. With issue B the pipes
  would have blocked the top screws.
* **TE-111 and TE-113 are now issue B:** the block has holes for the belt
  tensioner, and the front sleeve moved to TE-125.
* **The liner is 10 mm shorter.** The first issue would have been hit by the crank's
  counterweights. Use issue B of TE-103.
* The crankshaft got a keyway for its gear, larger thrust faces and a 115 mm
  flange for the oil seal. The balance shafts got longer drive ends, and one
  fixed bearing each. TE-105, TE-106 and TE-107 are now issue B too.
* **The V8's rod is 0.80 kg with shells and bolts, not 0.60.** The first figure was too light for a
  strong enough rod. The V8 still passes all its checks.
* The test engine's crank pin is 26 mm between the webs. The V8's two rods share
  a pin with less room than its R3 fillets need, so the V8's crank needs
  another look when it is detailed.
* **TE-118, TE-123 and TE-124 are now issue B.** The head got a new water path and
  thicker metal after its [heat and stress analysis](test-engine-head.md#heat-and-stress-at-full-power).
  In the cam carrier, two of the lid's bolt holes ran into the end plates' holes,
  and the bolt heads had no room under the lid. Don't use issue A.
* **The head studs pull with 52 kN each, not 60** ([why](test-engine-joint.md#what-the-analysis-changed)).
  TE-111 is now issue C.
* **TE-101, TE-109, TE-112, TE-114 and TE-117 are now issue B,** for the
  [oil circuit](test-engine-fluids.md#what-changed-in-other-parts). Don't use issue A.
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
| Crank: unbalance left with the rod on the pin | 118 g mm | at most 1,000 g mm | yes |
| Crank flange: friction grip over the largest gas torque | 1.30 | at least 1.20 | yes |
| Counterweight to piston skirt, bottom dead center | 9.0 mm | at least 3.0 mm | yes |
| Counterweight to the liner's lower end | 9.9 mm | at least 5.0 mm | yes |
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
| crankshaft | 11.2 |
| liner | 1.35 |
| flywheel | 40.9 |

| balance shaft | mass times radius, g mm | weight width, mm | force at 7,000 engine rpm, kN |
|---|---|---|---|
| First-order shaft | 20,855 | 49.6 | 11.2 |
| Second-order shaft | 1,515 | 6.5 | 3.3 |

| also solved | value |
|---|---|
| crank counterweight, half angle | 63.4° |

<!-- end of results -->

<!-- results: written by hardware/test_engine/housing.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Main bearing caps: bolt clamp over the gas load | 4.1 | at least 2.5 | yes |
| Main bearing caps: fatigue safety in bending | 4.0 | at least 2.0 | yes |
| Main bearing bolts: thread shear in the iron | 80 MPa | at most 192 MPa | yes |
| Crankcase: thinnest iron between main bearing, bolts and shaft bores | 8.0 mm | at least 7.0 mm | yes |
| Crankcase wall: fatigue safety, stress factor 3 | 5.8 | at least 3.0 | yes |
| Head studs: clamp over the gas load | 2.75 | at least 2.70 | yes |
| Head studs: thread shear in the iron | 98 MPa | at most 192 MPa | yes |
| Block: pressure under the liner's flange | 151 MPa | at most 320 MPa | yes |
| Block: shear through the ledge that holds the liner | 84 MPa | at most 124 MPa | yes |
| Liner and piston: skirt left inside the liner at bottom dead center | 3.2 mm | at least 2.0 mm | yes |
| Rear main: end float, smallest | 0.16 mm | at least 0.10 mm | yes |
| Rear main: end float, largest | 0.16 mm | at most 0.20 mm | yes |
| Gears: center distances off nominal | 0.0000 mm | at most 0.0010 mm | yes |
| Gears that must not touch: smallest gap | 5.2 mm | at least 3.0 mm | yes |
| Balance shafts: speed error against crank and twice crank | 0 | at most 0 | yes |
| Gears: bending at the tooth's root | 93 MPa | at most 300 MPa | yes |
| Gears: contact pressure | 623 MPa | at most 1,100 MPa | yes |
| Gears: speed at the pitch circle | 29 m/s | at most 35 m/s | yes |
| Idlers: bearing speed | 9,333 rpm | at most 20,000 rpm | yes |
| Idlers: bearing life at 7,000 engine rpm | 1,651 h | at least 500 h | yes |
| Parts that share space, anywhere in a turn | 0 mm³ | at most 1 mm³ | yes |

| part | mass, kg |
|---|---|
| crankcase | 32.8 |
| main bearing cap, each | 1.26 |
| cylinder block | 8.0 |
| front cover | 3.5 |
| rear cover | 0.52 |
| sump | 5.8 |

| gear (sides seen from the front) | teeth | y, mm | z, mm | turns per crank turn | tooth from keyway |
|---|---|---|---|---|---|
| crank | 40 | 0.000 | 0.000 | +1.000 | +0.00° |
| idler, right | 40 | -79.407 | 9.719 | -1.000 |  |
| first-order shaft, right | 40 | -122.000 | -58.000 | +1.000 | +3.62° |
| second-order shaft, right | 20 | -112.000 | 60.095 | +2.000 | +0.62° |
| first idler, left | 30 | 66.308 | 22.432 | -1.333 |  |
| second idler, left | 30 | 125.380 | 11.918 | +1.333 |  |
| first-order shaft, left | 40 | 122.000 | -58.000 | -1.000 | -2.00° |
| second-order shaft, left | 20 | 112.000 | 60.095 | -2.000 | +8.50° |

<!-- end of results -->

The checks use beam formulas with published stress factors, at the largest gas
pressure and at overspeed. "Parts that share space" turns the crank, rod and
balance shafts through a full turn and looks for any overlap. The checks don't
replace stress analysis of the crankcase, rod and crank, vibration of the gears
and of the crank with the dynamometer, or the bearing maker's own calculation.
Bearing ratings are typical catalog values, and the gears' shock and drag loads
are assumed.

**Safety:** the flywheel stores about 240 kJ at 7,000 rpm. Run it only inside the
[enclosure](test-engine-stand.md), once a burst test has proven it, in a proper test cell, with trained people.
