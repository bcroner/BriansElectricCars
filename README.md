# BriansElectricCars

An open electric car **base**: a complete rolling chassis with the occupant safety
cell, battery, drive units, suspension, brakes, glazing, interior structure and
software. Its designs are free for anyone to use, build and improve. The base is
made to be finished by **brand partners**, who design and fit their own body
exterior (skins, fascias, lamps styling, wheels, emblems, trim) to it through
one published interface: the **Body Mount Interface Standard (BMIS)**, now at v0.2.

* **Free, entirely.** BriansElectricCars charges nothing for anything: the
  designs, the software, the standard, and the use of its name and logo cost
  nothing, for anyone. This project is a service to others.
* **Manufacturing cost target:** $200,000 to build a base at low volume
  (parts, materials, labour, testing), before a brand partner's body exterior.
  None of it goes to BriansElectricCars.
* **One base, many brands.** Any upstart can become a car brand without
  designing a car: it designs a body module to BMIS, fits it, and sells the
  finished vehicle under its own name.
* **Status:** specification draft, BMIS v0.2. Nothing here has been built,
  prototyped, crash-tested or certified. Every number is a design target.

## What's here

| path | what |
|---|---|
| [`docs/platform-spec.md`](docs/platform-spec.md) | the base: architecture, dimensions, battery, drive, chassis, safety cell, electrical, software |
| [`docs/body-mount-interface.md`](docs/body-mount-interface.md) | BMIS v0.2: what the base fixes, what a body module may change, hardpoints, loads, lamps, electrical, identity |
| [`hardware/bmis/hardpoints.toml`](hardware/bmis/hardpoints.toml) | the BMIS mount points, envelopes and limits, machine-readable |
| [`hardware/base_cad/`](hardware/base_cad/) | reference CAD of the base for body designers: structure volume, the 66 hardpoint inserts, wheel envelopes over full steering and travel, keep-outs, and the largest body envelope, as STEP, STL and drawings; built from the hardpoint table and checked against it |
| [`software/bmis_lamp/`](software/bmis_lamp/) | the lamp bus: CAN message database (DBC) and the reference lamp-module behaviour, with tests |
| [`software/bmis_check/`](software/bmis_check/) | checks a body module description against BMIS (mass, center of gravity, mount loads in every load case, lamp zones, envelope) and estimates range |
| [`docs/brand-program.md`](docs/brand-program.md) | how brand partners work: everything free, the conditions on the name and marks, who certifies what |
| [`docs/regulatory.md`](docs/regulatory.md) | the US path: base as an *incomplete vehicle*, brand partner as *final-stage manufacturer* (49 CFR 567 and 568) |
| [`TRADEMARKS.md`](TRADEMARKS.md) | the BriansElectricCars name and logo are not covered by the open licenses |

## Licensing

* **Software** (`software/`, and any vehicle firmware and apps added later):
  GNU Affero General Public License v3 ([`LICENSE`](LICENSE)). The Affero
  network clause matters here: connected-car services built on this code must
  publish their changes too.
* **Hardware designs and the BMIS documents** (`hardware/`, `docs/`): CERN Open
  Hardware Licence v2, Strongly Reciprocal ([`LICENSES/CERN-OHL-S-2.0.txt`](LICENSES/CERN-OHL-S-2.0.txt)),
  the hardware counterpart of the GPL family. The AGPL is written for software
  ("source code", "object code", "conveying"); CERN-OHL-S is written for
  designs that become physical products and requires anyone who ships products
  from modified designs to publish those modifications.
* **The name and logo** are trademarks, licensed free to anyone whose product
  meets the conditions in [`TRADEMARKS.md`](TRADEMARKS.md). The conditions are
  there so the name can't be put on an unsafe car; there is no fee.

## The vehicle in one paragraph

A 3,000 mm wheelbase skateboard with a structural 800 V, 120 kWh (usable) pack
forming the floor, dual permanent-magnet drive units (front 250 kW, rear
350 kW), adjustable air suspension so one base can carry sedan or fastback
bodies at a low or raised stance, and a steel and aluminium safety cell that carries every
crash load. Body modules are non-structural: they bolt to 66 hardpoints on the
base, may weigh up to 300 kg, and must keep lamps inside the zones that let
the finished car meet lighting rules. Estimated range with the example body
(173 kg, CdA 0.58 m²) at a steady 65 mph: about 455 miles.

## Contributing

Issues and pull requests are welcome. Changes to BMIS are versioned: a body
module declares which BMIS version it was designed for, and bases declare which
versions they accept.
