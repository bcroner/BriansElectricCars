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
| FMVSS 301, 305a | fuel-system / electric-powertrain integrity | base |
| 49 CFR 581 | bumpers | base (bumper beams); brand partner (fascias must not interfere) |
| EPA | no tailpipe emissions for a battery-electric vehicle; range and efficiency labelling still applies (to be confirmed) | base builder and brand partner |

## Still to work out

* Recall responsibility between base builder and brand partner, and whether
  the base builder should assume final-stage responsibility for some partners
  (49 CFR 568.7 allows it).
* Low-volume options while the base is built in small numbers.
* Requirements outside the US (EU type approval treats multi-stage vehicles
  differently and adds pedestrian protection, which affects front-end
  styling).
