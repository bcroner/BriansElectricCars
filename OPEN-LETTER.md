# An open letter to the people who build cars

*December 31, 2026*

To the engineers, designers, test teams, lawyers and managers at Bentley, Chrysler, Ferrari, Ford,
Genesis, Hyundai, Infiniti, Koenigsegg, Lamborghini, Lexus, Maserati, Mercedes-Benz, Nissan, Porsche,
Rolls-Royce, Toyota and Volkswagen, and to everyone else who makes cars or their parts:

BriansElectricCars is an open design for a high-performance hybrid car: safety cell, V8, gearbox,
suspension, brakes and software. Anyone may use it, build it, sell it and improve it. It costs nothing,
and I charge no fees of any kind. It is offered as a service to others.

The idea is one shared base with many brands on top. The base carries the crash loads and
the drivetrain. Each brand designs its own body and bolts it to 66 published mounting points. A company that
could never afford to develop a whole car could then make one, and an established one could spend its effort
on what its customers see and feel.

**It is a paper design, and I want you to know that first.** Nothing has been built, crash-tested or
certified, and no licensed engineer has signed off any of it. The numbers are targets and calculations.
Some margins are thin, and at least one part, the V8's head studs, is known to need a redesign. You have
spent careers learning what calculations like these miss. That is why I am writing to you.

**What I am asking for:** pick one part you know well, spend an hour on it, and tell us what is wrong.
If you can do more, a test, a measurement or a corrected design would help most.

What you get is the design itself, with every correction anyone else makes, free to use on the
license's terms. Quality, safety, durability and performance come first here, so a finding that sets us back
is as welcome as one that moves us forward.

Thank you for reading.

**Brian Edward Croner**<br>
Owner, RZN AI, LLC<br>
BriansElectricCars<br>
[brian@rznai.com](mailto:brian@rznai.com) · [949-316-7969](tel:+19493167969)

---

## Why this could pay for you

* **The designs are free.** You pay to build the car. You set your own price and keep your own profit, and none
  of it comes to me.
* **Building one base is estimated at about $270,000** at 500 a year: parts, labor, plant and end-of-line tests. Your
  body, wheels, warranty, financing and profit come on top.
* **Proving it is the big bill, and it isn't paid yet.** Detailed engineering, prototypes, crash tests, tooling and
  certification are estimated at about $536 million, once. What exists today is the concept work before that.
* **That bill can be shared.** The same base needs most of it only once, however many brands use it:

| who carries the one-time costs | bases a year | added to each base, over five years |
|---|---:|---:|
| one maker alone | 500 | about $214,000 |
| five makers together | 2,500 | about $43,000 |

* **Coming early has a point.** The base is still on paper, so what you need can still shape it.

These are middle estimates without supplier quotes. The one-time costs could be anywhere from $219 million to
$1.1 billion, and more volume may need more tooling than is counted here. No cars have been ordered,
and demand hasn't been tested. The [cost model](docs/cost-breakdown.md) is open: change its
numbers for your own and see what comes out. If companies want to share costs, that
agreement is theirs to make, through their own lawyers and not in this project's public pages.

## Start here: find your job

Nothing to install. Every link opens in a browser; CAD files are STEP and download from the page.

| your work | open this | the question we most need answered |
|---|---|---|
| engines | [open V8](docs/engine.md), [cylinder](docs/cylinder.md) | How should the head studs be laid out, and is the knock estimate believable? |
| pistons, heads, materials | [piston and head](docs/piston-and-head.md), [alloy tests](docs/head-alloy-tests.md) | Is a printed aluminum head sensible here, and would you choose this alloy? |
| test cells | [test stand](docs/test-engine-stand.md), [drawings (PDF)](hardware/test_engine/out/test_engine_drawings.pdf) | Would you run this engine in your cell? If not, what has to change? |
| body structure, crash | [safety cell](docs/safety-cell.md), [CAD](hardware/safety_cell/out/safety_cell.step) | Which crash case breaks this structure first? |
| gearboxes, hybrid drives | [gearbox](docs/gearbox.md), [CAD](hardware/gearbox/out/open_gearbox.step) | Can this gear layout be built, and can its 3 to 4 shift be made smooth? |
| chassis, brakes | [suspension](docs/suspension.md), [brakes](docs/brakes.md) | What will the links, bushings and calipers do that our formulas don't show? |
| cooling, aerodynamics | [cooling](docs/cooling.md) | Are our estimates of the air losses in the nose realistic? |
| body design | [body mounting standard](docs/body-mount-interface.md), [CAD of the base](hardware/base_cad/out/bmis_reference_assembly.step) | Could you design a body you are proud of inside these limits? |
| electronics, software | [powertrain interface](docs/powertrain-interface.md), [checkers](software/) | Are the messages and time limits safe? |
| certification, legal | [regulatory path](docs/regulatory.md), [license](LICENSE), [trademarks](TRADEMARKS.md) | What would stop a car made this way from being sold? |
| manufacturing | [platform](docs/platform-spec.md), [cost model](docs/cost-breakdown.md) | Which part can't be made the way it is drawn? |
| sedans and sports cars | [sports sedan](docs/sedan.md), [hybrid supercar](docs/supercar.md) | What would you change before going further? |

Reviewing in depth? The [review guide](docs/review-guide.md) ranks the open problems and thinnest margins.

## How to take part

**Rather not post in public first?** Write to Brian Edward Croner at [brian@rznai.com](mailto:brian@rznai.com) or call
[949-316-7969](tel:+19493167969) (+1 from outside the US; California time). Please send nothing confidential that way either.

**1. Report a finding.** Open the [design finding form](https://github.com/bcroner/BriansElectricCars/issues/new?template=design-finding.yml),
say where and what, and submit. You need a free GitHub account. One sentence is enough.

**2. Offer a test, a part, data or time.** Use the
[offer form](https://github.com/bcroner/BriansElectricCars/issues/new?template=offer.yml). The most useful offers now are:

* the [cylinder head alloy samples](docs/head-alloy-tests.md): the first physical test, with the
  [request and drawings (PDF)](hardware/head_alloy_samples/out/head_alloy_sample_drawings.pdf) ready to send to a lab;
* a review of the [test engine drawings](docs/test-engine.md) by an engine designer;
* a burst test, or a checked impact simulation, of the [flywheel enclosure](docs/test-engine-stand.md);
* a crash simulation of the [safety cell](docs/safety-cell.md).

**3. Fix something yourself.** Open the file on GitHub, press the pencil, make the change and choose
*Propose changes*. GitHub makes your copy and the pull request. Most dimensions are in the `.toml` files,
and the scripts next to them rebuild the CAD and the checks.

**4. Design a body for the base.** Load the
[reference CAD](hardware/base_cad/out/bmis_reference_assembly.step), then copy
[this example description](software/bmis_check/examples/aurora_suv.toml) and put in your own numbers. The checker says
whether it fits. It needs Python 3.11 or newer and nothing else:

```
git clone https://github.com/bcroner/BriansElectricCars.git
cd BriansElectricCars
python3 software/bmis_check/bmis_check.py software/bmis_check/examples/aurora_suv.toml
```

No git? [Download everything as a ZIP](https://github.com/bcroner/BriansElectricCars/archive/refs/heads/main.zip).
Questions and first results can go in the
[body module form](https://github.com/bcroner/BriansElectricCars/issues/new?template=body-module.yml).

## Before you post: for you and your legal department

* **Everything here is public.** Post nothing confidential: no unreleased products, supplier terms or
  test data that isn't yours to share. Ask your employer first if your contract calls for it.
* **Keep to engineering.** Many of you compete with each other. Don't post prices, volumes, costs or
  market plans.
* **The license is the [GNU AGPL, version 3 or later](LICENSE).** You may use the designs commercially. Whoever passes on
  the files, changed or not, does so under the same license, with the editable source. Contributions come in under that
  license too, and its section 11 includes a patent license from contributors for what they contribute. Have your
  lawyers read it before you contribute designs or code.
* **The designs come without warranty, and no patent search has been done.** Don't build or drive
  anything from them without your own engineering, testing and approval.
* **Taking part commits you to nothing,** and we won't call a company a partner or supporter because
  someone there wrote to us.

This is an independent project. None of the companies named above has endorsed it, taken part in it or
been asked to approve this letter. Their names belong to their owners.
