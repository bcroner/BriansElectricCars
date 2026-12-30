# Manufacturing cost breakdown

What one base costs to build, against the target of
$270,000 at 500 a year. The figures live in
[`cost/base_costs.toml`](../cost/base_costs.toml), and
[`cost/cost_model.py`](../cost/cost_model.py) calculates the tables below.

## Result

**The current specification meets the target in the mid estimate, with no
margin.** At 500 bases a year it comes to $269,700 to build, with a range from
$167,000 to $433,000.

**The target covers building only.** The design, test and tooling work before
the first sale is separate: about $540 million in the mid case, from
$219 million to $1.1 billion. It includes developing the V8 and gearbox from
scratch. Recovered over five years at 500 a year, it adds about $214,000 per
base, for $484,000 in all.

This is an early estimate. There are no supplier quotes behind it, and 21 of
its 25 parts lines are engineering judgment. The low and high columns assume
that every line lands low or high together, so the true cost is more likely to
fall toward the middle.

## What is counted

* **Counted:** everything the platform spec assigns to the base, build labour,
  plant cost, freight, scrap and end-of-line tests.
* **Not counted:** the body module, wheels and tires, taxes, tariffs,
  delivery to the buyer, warranty, recalls, product
  liability, financing, and anyone's profit.
* **Engine and gearbox:** the project's own [open V8](engine.md) and
  [open gearbox](gearbox.md). Their cost per base is still anchored to the
  prices of comparable finished units. Making only 500 a year in-house could
  cost more.

<!-- cost tables: written by cost/cost_model.py -->

### One base at 500 a year

| | low | mid | high | basis |
|---|---:|---:|---:|---|
| **Powertrain** | **$49,700** | **$73,000** | **$107,500** | |
| Engine module, dressed, with controller | $21,000 | $30,000 | $45,000 | price |
| Gearbox module: P2 motor, inverter, clutch, 8-speed | $14,000 | $20,000 | $28,000 | price |
| All-wheel drive: center coupling, front and torque-vectoring rear differentials, shafts | $6,000 | $9,000 | $13,000 | estimate |
| Exhaust: heated catalyst, particulate filter, mufflers | $5,000 | $8,000 | $12,000 | estimate |
| Fuel and evaporative system | $1,200 | $2,000 | $3,500 | estimate |
| Cooling: radiators, charge-air coolers, pumps, fans, shutters | $2,500 | $4,000 | $6,000 | estimate |
| **Battery and charging** | **$7,900** | **$16,900** | **$28,400** | |
| Traction battery, 34 kWh gross | $4,900 | $11,900 | $20,400 | price |
| Charger, DC converter, inlet, high-voltage wiring | $3,000 | $5,000 | $8,000 | estimate |
| **Chassis** | **$30,500** | **$48,500** | **$70,000** | |
| Carbon-ceramic brakes, calipers, brake by wire | $14,000 | $22,000 | $32,000 | price |
| Air suspension, adaptive dampers, arms, hubs | $9,000 | $14,000 | $20,000 | estimate |
| 48 V active anti-roll bars | $3,000 | $5,000 | $7,000 | estimate |
| Steering, front and rear | $2,500 | $4,000 | $6,000 | estimate |
| Subframes and mounts | $2,000 | $3,500 | $5,000 | estimate |
| **Structure** | **$24,500** | **$40,000** | **$63,500** | |
| Safety cell and crash structures | $15,000 | $24,000 | $38,000 | estimate |
| Door, hood and liftgate inners, hinges, latches | $4,000 | $7,000 | $11,000 | estimate |
| Glazing, regulators, wipers | $2,500 | $4,000 | $6,500 | estimate |
| Corrosion protection, sealing and base paint | $3,000 | $5,000 | $8,000 | estimate |
| **Interior and safety** | **$13,000** | **$21,000** | **$32,500** | |
| Seats, belts, airbags | $5,000 | $8,000 | $12,000 | estimate |
| Climate system with heat pump | $2,000 | $3,000 | $4,500 | estimate |
| Displays, controls, audio | $3,000 | $5,000 | $8,000 | estimate |
| Dash structure, insulation, carpets | $3,000 | $5,000 | $8,000 | estimate |
| **Electrical** | **$8,000** | **$12,500** | **$20,000** | |
| Zone controllers, wiring, 48 V and 12 V systems | $6,000 | $9,000 | $14,000 | estimate |
| Cameras, radar, lidar | $2,000 | $3,500 | $6,000 | estimate |
| **Other** | **$2,000** | **$3,500** | **$6,500** | |
| Fluids, fasteners, consumables | $1,000 | $1,500 | $2,500 | estimate |
| End-of-line and conformity testing | $1,000 | $2,000 | $4,000 | estimate |
| **All parts** | $135,600 | $215,400 | $328,400 | |
| Inbound freight and scrap | $4,100 | $10,800 | $26,300 | |
| Build labour | $11,700 | $19,500 | $38,000 | |
| Plant cost per base | $16,000 | $24,000 | $40,000 | |
| **Cost to build one base** | $167,400 | $269,700 | $432,700 | |

### Spent once, before the first sale

| | low | mid | high |
|---|---:|---:|---:|
| Engineering and software | $80M | $200M | $450M |
| Tooling and plant fit-out, low-volume tools | $25M | $60M | $120M |
| Prototypes | $10M | $25M | $50M |
| Crash and safety test program | $3M | $8M | $15M |
| Emissions, on-board diagnostics and durability certification | $1M | $3M | $8M |
| Open V8: test engines, proving, tooling | $60M | $150M | $300M |
| Open gearbox: prototypes, proving, tooling | $40M | $90M | $200M |
| **Total** | **$219M** | **$536M** | **$1,143M** |

### How volume changes the mid case (one-off costs spread over 5 years)

| bases a year | cost to build one | one-off share | both |
|---:|---:|---:|---:|
| 100 | $427,400 | $1,072,000 | $1,499,400 |
| 250 | $318,500 | $428,800 | $747,300 |
| 500 | $269,700 | $214,400 | $484,100 |
| 1,000 | $235,300 | $107,200 | $342,500 |
| 3,000 | $196,400 | $35,700 | $232,100 |

### Yearly volume needed to meet $270,000

| | low | mid | high |
|---|---:|---:|---:|
| building cost only | about 100 | about 500 | about 9,000 |
| one-off costs included | about 450 | about 1,800 | over 10,000 |

<!-- end of cost tables -->

The volume tables rest on an assumed 10% fall in parts cost for each doubling
of volume, and a plant cost that stays fixed. At several thousand a year the
plant would have to grow, so those rows are optimistic.

## Where the anchored figures come from

| line | published price | how it was used |
|---|---|---|
| engine | A 650 hp supercharged GM LT4 sells for [$20,806](https://www.crateenginedepot.com/GM-Performance-Crate-Engines/Chevy-LT-and-L8T-Engines/LT4-Wet-Sump-Chevrolet-Performance-Crate-Engine-19543095). A Mercedes-AMG M177 long block starts at [$29,999](https://ypgmotorsport.com/blogs/news/mercedes-amg-crate-engines-explained-m156-m177-m178-specs-cost-how-to-buy). | low case near the first; mid near the second, which excludes some dressing |
| gearbox | An upgraded ZF 8HP95 with torque converter sells for [$14,995](https://nextgendiesel.com/products/project-carbon%E2%84%A2-zf-8hp95-w-torque-converter-1800hp), without a hybrid motor. | mid case adds about $5,000 for motor, inverter and clutch |
| battery | BloombergNEF's 2026 North American average is [$145 per kWh](https://evxl.co/2026/12/07/bnef-battery-pack-prices-rise-2026-us-packs-16-percent/). | low case; mid ($350) and high ($600) allow for a small, high-power pack bought in small numbers |
| brakes | One genuine Urus front ceramic disc retails at [£8,194](https://www.eurospares.co.uk/Parts/4M0615302N) before VAT. An aftermarket front pair costs [€10,999](https://jt-products.eu/en/product/endura-ceramic-brake-disc-set-front-lamborghini-urus-4m0615302b-4m0615301br) with VAT. | whole-car set, assuming a maker pays well below retail |
| labour | A Bentley Bentayga Speed takes [127 hours](https://www.carmudi.com.ph/journal/bentley-shows-elaborate-process-behind-building-bentayga-speed/) in a mature plant. | 180 to 400 hours, for a new builder with less automation |
| certification fee | EPA charges [$32,317](https://www.epa.gov/ve-certification/fees-information-motor-vehicle-and-engine-compliance-program) per federal light-duty certificate in 2026. | a small part of the certification line; testing is the rest |
| one-off costs | Launching Ineos Automotive had cost its owner [more than $1.5 billion](https://jalopnik.com/the-ineos-grenadier-has-already-cost-owner-jim-ratcliff-1850087840). | shows that even the high case here is lean, because it assumes a small plant and contract suppliers |

Prices were read in December 2026.

## Staying within $270,000

The mid case has only $300 to spare, so any line that comes in high needs a
saving elsewhere:

* **Specification.** The ceramic brakes, active anti-roll bars and the camera,
  radar and lidar set cost about $32,000 together, with freight and scrap.
  Simpler versions would save part of that.
* **Volume.** Going from 500 to 1,000 a year saves about $34,000 per base.
  Several base builders buying parts together could get much of that without
  each being large.
* **Shared parts.** Using an existing production platform's suspension,
  steering, seats and electronics attacks the largest group of estimates.

Volunteer design work lowers the engineering lines. It doesn't
lower the cost of building each base, and crash tests, tooling and
certification still have to be paid for.

## Next

Get machining, casting and parts quotes for the five largest lines: engine,
safety cell, brakes, gearbox and suspension. They are half of the mid-case parts cost.
