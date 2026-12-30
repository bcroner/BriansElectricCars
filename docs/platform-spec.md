# BriansElectricCars base: platform specification v0.3

A high-performance plug-in hybrid SUV base. Status: draft design targets.
Nothing here is validated by build or test.

## 0. Benchmark

The performance target is the top plug-in hybrid Urus, the Lamborghini Urus
SE Performante: twin-turbo 4.0 L V8 plus an electric motor in the 8-speed
automatic, 812 hp and 738 lb-ft combined, a 25.9 kWh battery under the load
floor, and about 37 miles of electric range ([sources](#sources)).

| | benchmark (Urus SE Performante) | BriansElectricCars base target |
|---|---|---|
| layout | front V8, P2 motor in the gearbox, AWD | same: front twin-turbo V8, P2 motor in an 8-speed automatic, AWD |
| combined power / torque | 812 hp / 738 lb-ft | 850 hp (634 kW) / 775 lb-ft (1,050 Nm) |
| traction battery | 25.9 kWh | 34 kWh gross, 30 kWh usable |
| electric range | about 37 miles (manufacturer claim) | 50 miles or more, city cycle |
| electric-only top speed | over 80 mph | 85 mph |
| top speed | 194 mph (Urus SE) | 196 mph, limited |
| 0 to 60 mph | 3.4 s to 62 mph (Urus SE) | 3.1 s with a 250 kg body module |

The benchmark figures are published claims; the base targets are this
project's design goals.

## 1. Scope: what the base is

The base is a complete, drivable vehicle missing only its exterior: an
*incomplete vehicle* in the US regulatory sense ([regulatory.md](regulatory.md)).
It contains every part that decides whether the car is safe to crash, brake,
steer, fuel and charge, and every part that decides its emissions, so a body
module never has to.

| the base provides (fixed) | the body module provides (brand's choice) |
|---|---|
| occupant safety cell: sills, A/B/C/D pillars, roof rails and bows, floor, firewall | outer skins: fenders, door outers, quarter panels, roof skin, hood and liftgate outers |
| front and rear crash structures and bumper beams | front and rear fascias and their carriers, grille, aero, exhaust finishers |
| door inners, hinges, latches, side-intrusion beams; hood and liftgate inners, hinges, latches | lamp housings, lenses and their styling, within the lamp zones |
| glazing: windshield, side and rear glass, regulators, wipers | wheels and tires (within the wheel envelope), badges, emblems, paint and wraps |
| engine, gearbox, P2 motor, traction battery, inverter, chargers | interior trim surfaces, seat covers, steering-wheel cover and badge |
| fuel system: tank, lines, evaporative-emissions system, capless filler | the fuel-filler and charge-port door skins |
| exhaust: manifolds, turbos, catalysts, particulate filter, mufflers, tailpipes | |
| cooling: radiators, charge-air coolers, battery and motor coolers, fans, active shutters | cooling openings in the fascia, at least the BMIS open area |
| suspension, steering, brakes, wheel hubs | optional active aero, on the BMIS 48 V supply |
| airbags, seat structures and belts, instrument and HMI hardware | body-module identity record (BMIS section 9) |
| lighting controller and lamp harness ends; software | |

The greenhouse (glass, pillars, roofline) is fixed by the base, because
roof-crush, glazing retention and side-impact compliance depend on it. Brand
differentiation is in everything around it.

## 2. Main dimensions

| | target |
|---|---|
| body style | five-door SUV with a liftgate |
| wheelbase | 3,000 mm |
| track, front / rear | 1,700 / 1,700 mm |
| finished-vehicle length allowed by BMIS | 4,950 to 5,250 mm |
| finished-vehicle width allowed (without mirrors) | up to 2,050 mm |
| roof height (normal ride height) | 1,640 mm; body module up to 1,660 mm |
| ground clearance (air suspension) | 150 to 250 mm; 190 mm normal |
| seating | 5 (2 + 3), or 4 individual seats |
| cargo | 600 L behind the rear seats |
| base curb mass, without body module | 2,330 kg |
| gross vehicle weight rating | 3,150 kg |

## 3. Powertrain

| | target |
|---|---|
| engine | 4.0 L V8, twin-turbo with the turbos inside the V ("hot V"), direct and port injection, 650 hp (485 kW), 605 lb-ft (820 Nm) |
| hybrid motor | permanent-magnet synchronous, between engine and gearbox (P2), 160 kW, 450 Nm, with a clutch so the car drives on electricity alone |
| gearbox | 8-speed automatic (torque converter replaced by the motor and clutch) |
| drive | all-wheel drive: active center coupling, front open differential, rear electronic torque-vectoring differential |
| combined system | 850 hp (634 kW), 775 lb-ft (1,050 Nm) |
| fuel | 85 L tank, premium unleaded (91 AKI); capless filler on the right rear quarter |
| emissions hardware | close-coupled catalysts, electrically heated catalyst (powered by the traction battery before cold start), gasoline particulate filter |
| emissions target | US EPA Tier 3 and California LEV IV certification, with Tier 3 Bin 70 as the floor ([regulatory.md](regulatory.md)) |
| drive modes | EV, hybrid, sport (charge-sustaining), track, off-road; battery charge hold and charge-by-engine |

The base uses its own [open V8](engine.md) and
[open 8-speed gearbox](gearbox.md), designed from scratch in this repository.
They are concepts today; the [powertrain plan](powertrain-plan.md) sets out
the tests they have to pass. The [powertrain interface](powertrain-interface.md)
fixes how they fit the base, so that each can be developed separately.

## 4. Traction battery

| | target |
|---|---|
| capacity | 34 kWh gross, 30 kWh usable |
| architecture | 400 V class; 108 cells in series |
| location | under the load floor, above the rear differential, inside the rear crash structure |
| mass | about 230 kg |
| thermal | liquid-cooled; shares the motor and cabin heat-pump circuits |
| protection | pyrotechnic disconnect on crash signal; isolation monitoring; venting downward and rearward, away from the cabin and the fuel tank |

## 5. Charging

| | target |
|---|---|
| connector | SAE J3400 (NACS), on the left rear quarter |
| AC | 11 kW on-board charger: 0 to 100 % in about 3 hours |
| DC | 50 kW: 10 to 80 % in about 25 minutes |
| bidirectional | vehicle-to-load, 3.6 kW |

## 6. Performance targets

| | target |
|---|---|
| 0 to 60 mph | 3.1 s, with a 250 kg body module |
| top speed | 196 mph, limited |
| electric-only top speed | 85 mph |
| electric range | 50 miles or more (city cycle); the BMIS checker estimates steady-65-mph range for each body |
| combined range | the BMIS checker estimates it for each body at a steady 65 mph |

## 7. Chassis

Concept designs: [suspension](suspension.md) and [brakes](brakes.md).

* Suspension: double wishbone front, five-link rear, three-chamber air
  springs, adaptive dampers, active anti-roll bars on 48 V. Ride height and
  spring rates are set from the body module's declared mass and center of
  gravity (BMIS section 9).
* Steering: electric, with rear-wheel steering (±4°).
* Brakes: carbon-ceramic, 440 mm front with 10-piston calipers, 410 mm rear;
  brake by wire blending motor regeneration (up to 0.25 g) with friction
  braking.
* Wheels: 22 or 23 inch, 5 x 120, inside the BMIS wheel envelope; tires up to
  295 mm front and 335 mm rear.

## 8. Safety cell and crash structure

Concept design: [safety cell](safety-cell.md).

* Materials: hot-formed boron steel for pillars, roof rails and sills;
  extruded and cast aluminium for front and rear crash structures.
* Load paths: every crash load runs through base structure. BMIS mounts are
  designed to retain body panels in a crash, never to carry crash load.
* Fuel tank between the rear-seat floor and the rear axle, ahead of the
  traction battery; both inside the protected zone of the rear crash
  structure.
* Targets: meet FMVSS 208 (occupant protection), 214 (side impact, pole
  included), 216a (roof crush), 226 (ejection mitigation), 301 (fuel-system
  integrity) and 305a (electric-powertrain integrity) as a completed vehicle
  with any BMIS-conforming body module.

## 9. Electrical

* High voltage: 400 V traction bus; 48 V primary low-voltage bus (active
  anti-roll bars, active aero, body loads); 12 V for legacy loads.
* Zonal architecture: four zone controllers on automotive Ethernet; CAN FD to
  lamps and body-module devices.
* Lighting: the base owns the lighting controller and all lamp logic; the body
  module owns the lamps, on the BMIS lamp connector (BMIS section 8.2).

## 10. Software

All vehicle software is AGPL-3.0-or-later: engine control, hybrid energy management,
battery management, motor and gearbox control, chassis control, the
body-module identity reader, the HMI and the companion app. Safety-relevant
functions are developed to ISO 26262 processes, and emissions-relevant
functions to the on-board diagnostics rules (OBD II); the source being open
does not change either obligation.

## 11. Manufacturing cost target

$270,000 to manufacture a base at 500 a year. BriansElectricCars takes
nothing: this is the builder's cost of parts, materials, labour and testing.
The [cost breakdown](cost-breakdown.md) puts the current specification at
$269,700 in its mid case, which leaves no margin. Engineering, tooling and
certification before the first sale are not in this figure.

## Sources

* Urus SE Performante: Edmunds, "Lamborghini Urus SE Performante Is the
  Sharpest Urus Yet" (812 hp, 738 lb-ft, 25.9 kWh, about 37 miles of
  electric range).
* Urus SE: Lamborghini, "Urus SE: The first Plug-in Hybrid Super SUV";
  Motor1 (194 mph top speed); Autocar (0 to 62 mph in 3.4 s); cars.com
  (electric-only top speed over 80 mph).
