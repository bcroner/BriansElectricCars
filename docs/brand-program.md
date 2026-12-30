# Brand program

How brand partners turn a BriansElectricCars base into their own car.

**BriansElectricCars charges nothing, for anything.** The designs, the
software, the Body Mount Interface Standard, the checker, the use of the
BriansElectricCars name and logo, and "BMIS Certified" conformance are all
free, to everyone. This project is offered as a service to others.

## Roles

* **Base builder.** Anyone who manufactures bases from these designs. The
  $270,000 figure in the platform spec is a target for what it costs to
  *manufacture* a base (parts, materials, labour, testing) at 500 a year. It is
  not a fee to anyone: no part of it goes to BriansElectricCars.
* **Brand partner.** Anyone who designs a body module to BMIS, fits it to
  bases, and finishes vehicles under their own brand. In the US they are the
  *final-stage manufacturer* and certify the completed vehicle
  ([regulatory.md](regulatory.md)).
* **Owner.** Whoever ends up with the car. Base builders and brand partners
  set their own prices for their own work, or none at all.

## What anyone may do, free and without asking

* Build, modify, sell, give away and service bases built from these designs.
* Design, build and fit body modules to BMIS, under any brand.
* Use every tool in this repository.

The license ([AGPL-3.0-or-later](../LICENSE)) asks one thing in return: anyone
who passes on changed designs or software does so under the same license, with
the source. It may not reach someone who only sells finished cars, so this
project asks builders to publish their improvements as well.

## The name and the marks: free, with conditions

The BriansElectricCars name and logo, and the "BMIS Certified" mark, are
licensed **free of charge** to anyone whose product meets the conditions in
[TRADEMARKS.md](../TRADEMARKS.md). The conditions exist only to protect
people: the name has to keep meaning "built to the open design and checked",
so that nobody can put it on an unsafe car.

1. **"BMIS Certified"**: for body modules that pass the conformance process
   below.
2. **"Built on BriansElectricCars"** and the logo: for vehicles whose base is
   built to the published design and whose body module is BMIS Certified.

## Conformance process (draft)

All steps are open; their results are published.

1. Run [`bmis_check`](../software/bmis_check/) on the module description:
   must conform.
2. Publish the module's measured mass and center of gravity, mount-load
   analysis and lamp test reports.
3. Fit test on a reference base: every hardpoint, clearance at full steering
   lock and suspension travel, closures, identity record read and accepted.
4. Retention test: the BMIS crash load cases on a sled for the heaviest
   groups (fascia carriers, hood, doors).
5. The certified module is listed publicly with its BMIS version.

Who runs fit and retention tests, and on whose reference base, is open: any
group with the equipment can volunteer, and anyone can repeat a test.

## What each party certifies

| | base builder | brand partner |
|---|---|---|
| crash, occupant protection, roof crush, battery integrity | yes, for every BMIS-conforming body | relies on the base's incomplete vehicle document |
| lighting (FMVSS 108) | lighting controller and wiring | lamps, positions, photometry |
| finished-vehicle label and certification | | yes, as final-stage manufacturer |
| body module mounts and retention | the base-side inserts | the body-side brackets and panels |

## Open questions

* Who keeps the list of certified body modules and reference test results.
* Warranty and recall: who stands behind a base when someone else has fitted
  the body ([regulatory.md](regulatory.md)).
