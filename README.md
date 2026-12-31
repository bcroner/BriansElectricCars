# BriansElectricCars

> **Do you build cars or their parts?** Read the [open letter](OPEN-LETTER.md): where to look for your kind
> of work, and how to take part.

An open **high-performance plug-in hybrid SUV base**: a complete rolling chassis
with the occupant safety cell, twin-turbo V8 and hybrid drive, battery, fuel and
exhaust systems, suspension, brakes, glazing, interior structure and software,
benchmarked against the top plug-in hybrid Urus (the SE Performante). Its designs are free for anyone to use, build and improve. The base is
made to be finished by **brand partners**, who design and fit their own body
exterior (skins, fascias, lamps styling, wheels, emblems, trim) to it through
one published interface: the **Body Mount Interface Standard (BMIS)**, now at v0.4.

* **Free, entirely.** BriansElectricCars charges nothing for anything: the
  designs, the software, the standard, and the use of its name and logo cost
  nothing, for anyone. This project is a service to others.
* **Manufacturing cost target:** $270,000 to build a base at 500 a year
  (parts, materials, labour, testing), before a brand partner's body exterior.
  None of it goes to BriansElectricCars. The
  [cost breakdown](docs/cost-breakdown.md) shows how it adds up.
* **One base, many brands.** Any upstart can become a car brand without
  designing a car: it designs a body module to BMIS, fits it, and sells the
  finished vehicle under its own name.
* **Status:** specification draft, BMIS v0.4, with first concept designs for
  the V8, gearbox, safety cell, brakes and suspension. Nothing here has been
  built, prototyped, crash-tested or certified. Every number is a design
  target or a first-order calculation.

![Safety cell, V8 and suspension together](hardware/safety_cell/out/chassis.png)

## What's here

| path | what |
|---|---|
| [`docs/platform-spec.md`](docs/platform-spec.md) | the base: benchmark, dimensions, hybrid powertrain, battery, charging, chassis, safety cell, electrical, software |
| [`docs/body-mount-interface.md`](docs/body-mount-interface.md) | BMIS v0.4: what the base fixes, what a body module may change, hardpoints, loads, keep-outs, cooling and heat requirements, lamps, electrical, identity |
| [`hardware/bmis/hardpoints.toml`](hardware/bmis/hardpoints.toml) | the BMIS mount points, envelopes and limits, machine-readable |
| [`hardware/base_cad/`](hardware/base_cad/) | reference CAD of the base for body designers: structure volume, the 66 hardpoint inserts, wheel envelopes over full steering and travel, keep-outs, and the largest body envelope, as STEP, STL and drawings; built from the hardpoint table and checked against it |
| [`software/bmis_lamp/`](software/bmis_lamp/) | the lamp bus: CAN message database (DBC) and the reference lamp-module behaviour, with tests |
| [`software/bmis_check/`](software/bmis_check/) | checks a body module description against BMIS (mass, center of gravity, mount loads in every load case, lamp zones, envelope, cooling and heat ratings) and estimates electric and fuel range |
| [`docs/powertrain-interface.md`](docs/powertrain-interface.md) | PTIS v0.1: how any engine that meets it fits the base: output, space, joint, mounts, heat, fuel, exhaust, control |
| [`hardware/powertrain/`](hardware/powertrain/) | the powertrain interface, machine-readable, and its reference CAD, checked against the base |
| [`software/ptis_check/`](software/ptis_check/) | checks an engine description against PTIS; control messages (DBC) and the reference engine-controller behaviour, with tests |
| [`docs/safety-cell.md`](docs/safety-cell.md) | concept design: occupant cell and crash structure, with the front crash rail |
| [`docs/engine.md`](docs/engine.md) | concept design: open 4.0 L twin-turbo V8 |
| [`docs/cylinder.md`](docs/cylinder.md) | one cylinder of the V8 in detail, checked against a production engine, and the single-cylinder test engine |
| [`docs/piston-and-head.md`](docs/piston-and-head.md) | temperature and stress in the V8's piston and cylinder head |
| [`docs/head-alloy-tests.md`](docs/head-alloy-tests.md) | **the first physical test**: samples of the cylinder head's alloy, with drawings and a request to send to a lab |
| [`docs/test-engine.md`](docs/test-engine.md) | detailed drawings of the single-cylinder test engine |
| [`docs/test-engine-head.md`](docs/test-engine-head.md) | the test engine's cylinder head, valves, cams and cam drive |
| [`docs/test-engine-joint.md`](docs/test-engine-joint.md) | the test engine's head studs and gaskets, and what seals each joint |
| [`docs/test-engine-fluids.md`](docs/test-engine-fluids.md) | the test engine's oil and water circuits and the piston cooling jet |
| [`docs/test-engine-gas.md`](docs/test-engine-gas.md) | the test engine's intake, exhaust and back-pressure valve, with a pressure-wave model |
| [`docs/test-engine-stand.md`](docs/test-engine-stand.md) | the test engine's stand, flywheel enclosure, belt guard, sensors and what stops the engine |
| [`docs/gearbox.md`](docs/gearbox.md) | concept design: open 8-speed hybrid gearbox, with its own gear layout |
| [`docs/powertrain-plan.md`](docs/powertrain-plan.md) | how the V8 and gearbox get built from scratch: the order of work and the test that ends each stage |
| [`docs/sedan.md`](docs/sedan.md) | concept design: **sports sedan** on the SUV base's V8, gearbox, suspension and brakes |
| [`docs/supercar.md`](docs/supercar.md) | concept design: **hybrid supercar**, V8 behind the seats, three electric motors |
| [`docs/cooling.md`](docs/cooling.md) | radiators and charge-air coolers: sizes, layout in the nose, and whether the engine stays cool enough |
| [`docs/suspension.md`](docs/suspension.md) | concept design: front double wishbones, rear five-link, steering |
| [`docs/brakes.md`](docs/brakes.md) | concept design: calipers that take ceramic or iron discs |
| [`docs/cost-breakdown.md`](docs/cost-breakdown.md) | what one base costs to build at different volumes, line by line, from [`cost/`](cost/) |
| [`docs/brand-program.md`](docs/brand-program.md) | how brand partners work: everything free, the conditions on the name and marks, who certifies what |
| [`docs/regulatory.md`](docs/regulatory.md) | the US path: base as an *incomplete vehicle*, brand partner as *final-stage manufacturer* (49 CFR 567 and 568) |
| [`OPEN-LETTER.md`](OPEN-LETTER.md) | **open letter to car makers**, with step-by-step ways to take part |
| [`docs/review-guide.md`](docs/review-guide.md) | for reviewers: open problems, thinnest margins and assumptions, most important first |
| [`TRADEMARKS.md`](TRADEMARKS.md) | the BriansElectricCars name and logo are not covered by the open license |

## Licensing

Copyright (C) 2026 Brian Croner and contributors.

* **Everything here is free and open source under the GNU Affero General
  Public License, version 3 or (at your option) any later version**
  ([`LICENSE`](LICENSE), SPDX `AGPL-3.0-or-later`): the vehicle, engine and
  gearbox designs, CAD files, drawings, data, documents and software. Anyone
  may use, study, change, share and sell them.
* **What it asks in return.** Anyone who passes on these files, or changed
  versions of them, must do so under the same license, with the editable
  source (for CAD, the scripts and data files that generate it). Anyone who
  runs a changed version of the software as a network service must offer its
  source to the users.
* **What it may not reach.** The AGPL was written for software. It covers the
  design files, but it may not oblige someone who only sells finished cars
  made from a changed design to publish that change. Please share changes
  anyway, so that every builder benefits.
* **No warranty.** The designs come without any warranty (AGPL sections 15
  and 16). None has been built or shown to be safe.
* **Earlier versions.** Hardware designs published here before this change
  were under CERN-OHL-S-2.0. Copies received under that license keep it.
* **The name and logo** are trademarks, licensed free to anyone whose product
  meets the conditions in [`TRADEMARKS.md`](TRADEMARKS.md). The conditions are
  there so the name can't be put on an unsafe car; there is no fee.

## The vehicles

### The SUV base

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

### The sports sedan and the supercar

Two more cars share its engine and much of its chassis. The
[sports sedan](docs/sedan.md) keeps the whole 850 hp drivetrain in a lower, lighter car
(2.7 s to 60 mph, calculated). The [hybrid supercar](docs/supercar.md) puts the V8
behind two seats with three electric motors: 981 hp and 2.4 s to 60 mph, calculated.
Both are earlier concepts than the SUV base, and neither has rules for brand bodies yet.

## Contributing

Issues and pull requests are welcome. The [open letter](OPEN-LETTER.md#how-to-take-part) shows how, step by
step. Contact: Brian Edward Croner, owner of RZN AI, LLC, [brian@rznai.com](mailto:brian@rznai.com),
[949-316-7969](tel:+19493167969). Changes to BMIS are versioned: a body
module declares which BMIS version it was designed for, and bases declare which
versions they accept.
