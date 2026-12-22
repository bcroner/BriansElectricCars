# Brand program

How brand partners turn a BriansElectricCars base into their own car, and
what is free and what is paid. Draft: the fees and contract terms are not set
yet.

## Roles

* **Base builder.** Anyone who manufactures bases from these designs. The
  $200,000 MSRP target is for a manufactured base, before any body module.
* **Brand partner.** A company that designs a body module to BMIS, fits it to
  bases, and sells the finished vehicles under its own brand. In the US it is
  the *final-stage manufacturer* and certifies the completed vehicle
  ([regulatory.md](regulatory.md)).
* **Customer.** Buys a finished vehicle from a brand partner, or buys a base
  and has a brand partner of their choice finish it.

## What is free

Everything under the open licenses, for anyone, with no permission and no fee:

* the base designs and software, to build, modify and sell bases;
* BMIS, to design, build and sell body modules under your own brand;
* the checker and every other tool in this repository.

The open licenses require that anyone who ships products from modified
designs or software also publishes those modifications under the same
licenses. Brand partners keep their own body-module designs private unless
they are modifications of designs in this repository.

## What is paid: the name and the marks

Copyleft licenses cannot charge for use of the designs. The brand program is
built on trademarks instead ([TRADEMARKS.md](../TRADEMARKS.md)):

1. **"BMIS Certified."** A body module that passes the conformance process
   (section 4) may carry the BMIS Certified mark, which tells buyers and
   insurers that it was checked against the interface. Fee per certified
   module design.
2. **"Built on BriansElectricCars."** A brand partner may use the
   BriansElectricCars name and logo in its marketing and on a badge, under a
   trademark license. Fee per vehicle, or per year.
3. **BriansElectricCars-branded vehicles.** Vehicles sold under the
   BriansElectricCars name itself, built by licensed partners.

Licenses are offered to anyone on the same published terms, so partners
compete on design, quality and price: an open market for body exteriors on a
common base.

## Conformance process (draft)

1. Run [`bmis_check`](../software/bmis_check/) on the module description:
   must conform.
2. Submit the module's CAD, mass and center-of-gravity measurements from a
   built module, mount-load analysis, and lamp test reports.
3. Fit test on a reference base: every hardpoint, clearance at full steering
   lock and suspension travel, closures, identity record read and accepted.
4. Retention test: the BMIS crash load cases on a sled for the heaviest
   groups (fascia carriers, hood, doors).
5. Certification is listed publicly with the module's BMIS version.

## What each party certifies

| | base builder | brand partner |
|---|---|---|
| crash, occupant protection, roof crush, battery integrity | yes, for every BMIS-conforming body | relies on the base's incomplete vehicle document |
| lighting (FMVSS 108) | lighting controller and wiring | lamps, positions, photometry |
| finished-vehicle label and certification | | yes, as final-stage manufacturer |
| body module mounts and retention | the base-side inserts | the body-side brackets and panels |

## Open questions for the owner

* Fee levels and structure for each license.
* Whether BriansElectricCars itself builds bases, licenses base builders, or
  both.
* Warranty: who warrants the base when a third party has fitted the body.
