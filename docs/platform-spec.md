# BriansElectricCars base: platform specification v0.1

Status: draft design targets. Nothing here is validated by build or test.

## 1. Scope: what the base is

The base is a complete, drivable vehicle missing only its exterior: an
*incomplete vehicle* in the US regulatory sense ([regulatory.md](regulatory.md)).
It contains every part that decides whether the car is safe to crash, brake,
steer and charge, so a body module never has to.

| the base provides (fixed) | the body module provides (brand's choice) |
|---|---|
| occupant safety cell: sills, A/B/C pillars, roof rails and bows, floor, firewall | outer skins: fenders, door outers, quarter panels, roof skin, hood and decklid outers |
| front and rear crash structures and bumper beams | front and rear fascias and their carriers, grille, aero |
| door inners, hinges, latches, side-intrusion beams; hood and decklid inners, hinges, latches | lamp housings, lenses and their styling, within the lamp zones |
| glazing: windshield, side and rear glass, regulators, wipers | wheels and tires (within the wheel envelope), badges, emblems, paint and wraps |
| battery, drive units, inverters, charging, thermal system | interior trim surfaces, seat covers, steering-wheel cover and badge |
| suspension, steering, brakes, wheel hubs | optional active aero, on the BMIS 48 V supply |
| airbags, seat structures and belts, instrument and HMI hardware | body-module identity record (BMIS section 9) |
| lighting controller and lamp harness ends; software | |

The greenhouse (glass, pillars, roofline) is fixed by the base in v0.1,
because roof-crush, glazing retention and side-impact compliance depend on it.
Brand differentiation is in everything around it. Later base variants (for
example a lower coupe greenhouse and a taller crossover greenhouse) can add
choices without changing BMIS for skins.

## 2. Main dimensions

| | target |
|---|---|
| wheelbase | 3,000 mm |
| track, front / rear | 1,680 / 1,690 mm |
| safety cell width at the B pillar | 1,840 mm |
| finished-vehicle length allowed by BMIS | 4,850 to 5,250 mm |
| finished-vehicle width allowed (without mirrors) | up to 2,050 mm |
| greenhouse height above ground (normal ride height) | 1,420 mm |
| ride height (air suspension) | 120 to 210 mm ground clearance |
| seating | 5 (2 + 3) |
| base curb mass, without body module | 2,150 kg |
| gross vehicle weight rating | 2,950 kg |

## 3. Battery

| | target |
|---|---|
| architecture | 800 V class; 200 cells in series, 3.65 V nominal (730 V nominal, 840 V full) |
| usable energy | 120 kWh |
| chemistry | nickel-rich NMC pouch cells; the pack design keeps cell-format choice open |
| structure | pack enclosure is a structural floor member of the safety cell (cell-to-pack) |
| mass | about 680 kg |
| thermal | liquid-cooled cold plates; heat pump shared with cabin |
| protection | pyrotechnic disconnect on crash signal; isolation monitoring; venting directed downward and rearward, away from the cabin |

## 4. Drive

| | target |
|---|---|
| front drive unit | 250 kW permanent-magnet synchronous motor, single-speed, open differential |
| rear drive unit | 350 kW permanent-magnet synchronous motor, single-speed, electronic limited-slip |
| system power | 520 kW (limited by pack discharge) |
| inverters | silicon-carbide, 800 V |
| 0 to 60 mph | about 3.3 s, with a 250 kg body module |
| top speed | 155 mph, limited |

## 5. Charging

| | target |
|---|---|
| connector | SAE J3400 (NACS) |
| DC fast charge | up to 350 kW at 800 V; 400 V chargers supported by boosting through the rear inverter |
| 10 to 80 % | about 18 minutes at a 350 kW charger |
| AC | 19.2 kW on-board charger |
| bidirectional | vehicle-to-home and vehicle-to-load, 11 kW |

## 6. Chassis

* Suspension: double wishbone front, five-link rear, two-chamber air springs,
  adaptive dampers. Ride height and spring rates are set from the body
  module's declared mass and center of gravity (BMIS section 9).
* Steering: electric, rack-mounted, with optional rear-wheel steering (±4°).
* Brakes: 400 mm front, 380 mm rear discs, six-piston front calipers; brake by
  wire with a hydraulic fallback; regeneration up to 0.3 g.
* Wheels: 20 to 22 inch, 5 x 120 bolt pattern, inside the BMIS wheel envelope.

## 7. Safety cell and crash structure

* Materials: hot-formed boron steel for pillars, roof rails and sills;
  extruded and cast aluminium for front and rear crash structures.
* Load paths: every crash load runs through base structure. BMIS mounts are
  designed to retain body panels in a crash, never to carry crash load.
* Targets: meet FMVSS 208 (occupant protection), 214 (side impact, pole
  included), 216a (roof crush, 3x vehicle weight), 301 and 305a (fuel-system
  and electric-powertrain integrity) as a completed vehicle with any
  BMIS-conforming body module.

## 8. Electrical

* Low voltage: 48 V primary bus, 12 V for legacy loads.
* Zonal architecture: four zone controllers (front, rear, left, right) on
  automotive Ethernet; CAN FD to lamps and body-module devices.
* Lighting: the base owns the lighting controller and all lamp logic
  (functions, timing, intensity commands). The body module owns the lamps
  themselves, on the standard BMIS lamp connector.

## 9. Software

All vehicle software is AGPL-3.0: battery management, motor control, chassis
control, the body-module identity reader, the HMI and the companion app.
Safety-relevant functions are developed to ISO 26262 processes; the source
being open does not change that obligation.

## 10. Manufacturing cost target

$200,000 to manufacture a base at low volume. BriansElectricCars takes
nothing: this is the builder's cost of parts, materials, labour and testing,
and leaves room for a premium build (hand-assembled safety cell, bought-in drive units and cells).
The cost breakdown and volume assumptions are still to be written.
