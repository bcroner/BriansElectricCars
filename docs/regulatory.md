# Regulatory path (United States)

Not legal advice. This is the intended path, to be reviewed by a lawyer who
works in vehicle safety compliance before anything is built for sale.

## Vehicles manufactured in two or more stages

US federal rules already describe the model this project uses. 49 CFR Part
568 covers vehicles manufactured in stages, with three roles:

* **Incomplete vehicle manufacturer**: here, the base builder. It must supply
  an *incomplete vehicle document* (IVD, 49 CFR 568.4) with each base, stating
  for each applicable Federal Motor Vehicle Safety Standard whether the base
  conforms as delivered, conforms if completed within stated conditions, or
  leaves conformity to the final-stage manufacturer. Later manufacturers may
  rely on the IVD as a basis for their certification.
* **Intermediate manufacturer**: anyone who does work between the base and
  the final stage (for example a separate paint or trim shop).
* **Final-stage manufacturer**: here, the brand partner. It completes the
  vehicle, certifies the completed vehicle (49 CFR 567.5), and attaches the
  certification label.

BMIS is designed so that the IVD can say, for most standards: *conforms if
completed with a body module that conforms to BMIS version X*. The BMIS
limits (mass, center of gravity, envelope, mount retention, lamp zones) are
the "stated conditions".

## Standards: who carries them

| standard | subject | carried by |
|---|---|---|
| FMVSS 108 | lighting | brand partner (lamps); base (controller, wiring) |
| FMVSS 111 | rear visibility | base (cameras, mirrors' mounting); brand partner (mirror housings if styled) |
| FMVSS 135 | brakes | base, within the BMIS mass and center-of-gravity limits |
| FMVSS 138 | tire pressure monitoring | base, within the BMIS wheel envelope |
| FMVSS 201 to 226 | occupant protection: interior impact, seats, belts, airbags, glazing, doors, side impact, roof crush, ejection mitigation | base |
| FMVSS 301, 305a | fuel-system integrity / electric-powertrain integrity | base |
| 49 CFR 581 | bumpers | applies to passenger cars only; an SUV base is normally classified as a multipurpose passenger vehicle (MPV), which also changes some FMVSS test procedures. The classification needs confirming |
| EPA and CARB emissions | exhaust, evaporative and refueling emissions, OBD II (see below) | base builder, for every body inside the BMIS road-load range |
| fuel economy and range label | city and highway fuel economy, electric range, charge-depleting energy use | base builder; brand partner's body must stay inside the road-load range |

## Emissions: the hybrid's largest certification task

A plug-in hybrid has a combustion engine, so it can't be sold in the US
without an EPA certificate of conformity, and in California and the states
that adopt its rules, a CARB executive order. Certification covers exhaust
emissions (Tier 3 / LEV IV), evaporative and refueling emissions, and on-board
diagnostics (OBD II), and it needs durability testing of the emissions
system. The base targets Tier 3 Bin 70 as a floor.

Certification is done for a test group at set test weights and road-load
coefficients. That is why BMIS limits body mass and drag area: every
BMIS-conforming body keeps the vehicle inside the road-load range the base
was certified for, so a brand partner doesn't need its own emissions test.
How a multi-stage vehicle's emissions certificate passes from base builder to
final-stage manufacturer under EPA and CARB rules still needs confirming with
counsel.

The open engine-control software (AGPL) has to meet OBD II and the
anti-tampering rules too: the calibration that is certified is the
calibration that ships, and modified engine software can't be sold for road
use without its own certification.

## Still to work out

* Recall responsibility between base builder and brand partner, and whether
  the base builder should assume final-stage responsibility for some partners
  (49 CFR 568.7 allows it).
* Low-volume options while the base is built in small numbers, including
  EPA's small-volume-manufacturer provisions for emissions and greenhouse-gas
  standards.
* Requirements outside the US (EU type approval treats multi-stage vehicles
  differently and adds pedestrian protection, which affects front-end
  styling).
