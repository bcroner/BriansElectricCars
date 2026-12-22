# BriansElectricCars

An open **high-performance plug-in hybrid SUV base**: a complete rolling chassis
with the occupant safety cell, twin-turbo V8 and hybrid drive, battery, fuel and
exhaust systems, suspension, brakes, glazing, interior structure and software,
benchmarked against the top plug-in hybrid Urus (the SE Performante). Its designs are free for anyone to use, build and improve. The base is
made to be finished by **brand partners**, who design and fit their own body
exterior (skins, fascias, lamps styling, wheels, emblems, trim) to it through
one published interface: the **Body Mount Interface Standard (BMIS)**, now at v0.3.

* **Free, entirely.** BriansElectricCars charges nothing for anything: the
  designs, the software, the standard, and the use of its name and logo cost
  nothing, for anyone. This project is a service to others.
* **Manufacturing cost target:** $200,000 to build a base at low volume
  (parts, materials, labour, testing), before a brand partner's body exterior.
  None of it goes to BriansElectricCars.
* **One base, many brands.** Any upstart can become a car brand without
  designing a car: it designs a body module to BMIS, fits it, and sells the
  finished vehicle under its own name.
* **Status:** specification draft, BMIS v0.3. Nothing here has been built,
  prototyped, crash-tested or certified. Every number is a design target.

## What's here

| path | what |
|---|---|
| [`docs/platform-spec.md`](docs/platform-spec.md) | the base: benchmark, dimensions, hybrid powertrain, battery, charging, chassis, safety cell, electrical, software |
| [`docs/body-mount-interface.md`](docs/body-mount-interface.md) | BMIS v0.3: what the base fixes, what a body module may change, hardpoints, loads, keep-outs, cooling and heat requirements, lamps, electrical, identity |
| [`hardware/bmis/hardpoints.toml`](hardware/bmis/hardpoints.toml) | the BMIS mount points, envelopes and limits, machine-readable |
| [`hardware/base_cad/`](hardware/base_cad/) | reference CAD of the base for body designers: structure volume, the 66 hardpoint inserts, wheel envelopes over full steering and travel, keep-outs, and the largest body envelope, as STEP, STL and drawings; built from the hardpoint table and checked against it |
| [`software/bmis_lamp/`](software/bmis_lamp/) | the lamp bus: CAN message database (DBC) and the reference lamp-module behaviour, with tests |
| [`software/bmis_check/`](software/bmis_check/) | checks a body module description against BMIS (mass, center of gravity, mount loads in every load case, lamp zones, envelope, cooling and heat ratings) and estimates electric and fuel range |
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

A five-door SUV base on a 3,000 mm wheelbase: a 650 hp twin-turbo 4.0 L V8
with a 160 kW motor between it and an 8-speed automatic, 850 hp and 775 lb-ft
combined, all-wheel drive with a torque-vectoring rear differential, a 30 kWh
(usable) battery under the load floor, an 85 L fuel tank, air suspension, rear
steer, carbon-ceramic brakes, and a steel and aluminium safety cell that
carries every crash load. Targets: 0 to 60 mph in 3.1 s, 196 mph, 50 or more
miles on electricity. Body modules are non-structural: they bolt to 66
hardpoints, may weigh up to 300 kg, must give the radiators enough open area
and stand the engine and exhaust heat, and must keep lamps inside the zones
that let the finished car meet lighting rules. With the example SUV body, the
checker estimates 76 miles on electricity and 460 more on a full tank at a
steady 65 mph (no heating, cooling or acceleration counted).

## Contributing

Issues and pull requests are welcome. Changes to BMIS are versioned: a body
module declares which BMIS version it was designed for, and bases declare which
versions they accept.
