# The test engine's head studs and gaskets: detailed drawings

Part of the [test engine's drawings](test-engine.md), sheets TE-128 to TE-130.

Status: for review, not approved for manufacture. A gasket maker has to detail
TE-129 and prove it.

Files: [`joint.toml`](../hardware/test_engine/joint.toml) has the sizes and
[`joint.py`](../hardware/test_engine/joint.py) the parts and checks. The forces
while running come from
[`head_fea.py`](../hardware/test_engine/head_fea.py), which holds the head on
these studs ([results](test-engine-head.md#heat-and-stress-at-full-power)).

| drawing | part |
|---|---|
| TE-128 | head stud, nut and sleeve, with the tightening steps |
| TE-129 | head gasket |
| TE-130 | lid gasket, and what seals each joint |

## How it works

* **Four M11 studs** run through head and block into the crankcase. Each pulls
  with 52 kN, set by measuring its stretch, 0.74 mm. Torque alone is too inexact.
* **A 20 mm sleeve sits under each nut** instead of a washer. It makes the stud
  longer, so the stud gives more as the hot aluminum head grows.
* **Only a narrow ring round the bore carries the force.** The rest of the gasket is
  0.2 mm thinner, so the head's rim, which bends down 0.16 mm, stays clear of it.
* **The gasket seals only combustion gas.** Head and block have separate water
  circuits, and no oil crosses the joint.
* An O-ring in each sleeve keeps the head's oil out of the stud holes.

## What the analysis changed

The studs were to pull with 60 kN each, and the first head analysis left that
force out. With it included:

* Warming up after a cold start, the hot head stretched the studs to 97 % of yield.
* The head bent more, and its fatigue safety fell to the limit of 1.50.
* The gasket had over four times the pressure it needs.

So the studs now pull with 52 kN. The gasket still keeps well over the pressure it
needs, and the studs stay below 90 % of yield.

## Checks

<!-- results: written by hardware/test_engine/joint.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Studs, weakest after settling: clamp over the gas load | 2.50 | at least 2.50 | yes |
| Stud: stress while tightening, of its yield | 77 % | at most 92 % | yes |
| Stud: stress warming up after a cold start, of its yield | 86 % | at most 92 % | yes |
| Stud: fatigue safety, thread rolled after heat treatment | 4.7 | at least 2.0 | yes |
| Nut: thread shear | 243 MPa | at most 347 MPa | yes |
| Crankcase: thread shear at the highest stud force | 132 MPa | at most 192 MPa | yes |
| Washer on the head: pressure at the highest stud force | 167 MPa | at most 170 MPa | yes |
| Block: pressure under the liner's flange, all studs at their highest | 203 MPa | at most 320 MPa | yes |
| Block: shear through the ledge, all studs at their highest | 113 MPa | at most 124 MPa | yes |
| Stud's top to the cam carrier | 4.0 mm | at least 3.0 mm | yes |
| O-ring in the sleeve: stays on the stud's smooth shank by | 0.3 mm | at least 0.2 mm | yes |
| Gap at the head's rim: the ring round the bore carries all the force | 0.091 mm | at least 0.020 mm | yes |
| Gasket's bore to the cylinder's | 0.5 mm | at least 0.4 mm | yes |

| stud | value |
|---|---|
| length, and free length under the nut | 235.8 mm, 196.8 mm |
| clamping force and stretch | 52 kN, 0.737 mm |
| stiffness | 71 kN/mm |
| torque to expect at that stretch | 96 Nm |
| force running, and the highest while warming up | 60 kN, 67 kN |
| what each firing adds | 1.6 kN |

| part | mass, g |
|---|---|
| head stud | 141614 |
| head nut | 19478 |
| head washer | 65787 |
| head gasket | 84351 |
| lid gasket | 41824 |

<!-- end of results -->

## Limits

* The gasket's stiffness and the pressure it needs are assumptions. The gasket maker
  must confirm them. Check the ring with pressure film before the first firing.
* Stud and block temperatures are estimates: 105 and 95 °C running, 40 and 60 °C
  while warming up.
* The head's alloy may creep under the sleeves. Measure the studs' stretch again
  after one hour and after ten.
* **The V8 can't copy this joint.** Neighboring cylinders would share the studs
  between them, so an inner cylinder would have the force of two studs, not four:
  about 1.4 times the gas load instead of 2.75. The V8 needs more or stronger studs.
