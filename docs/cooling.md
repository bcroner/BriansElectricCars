# Cooling: engine radiators and charge-air coolers

Can the base keep the [open V8](engine.md) as cool as its
[cylinder head](piston-and-head.md) needs? This sizes the radiators and checks
that they fit in the nose.

Status: concept. Calculated, not tested.

![Radiators from above and from the front](../hardware/cooling/out/cooling_layout.png)

Layout to scale. Red carries engine coolant, blue charge air. Seen from the
front, a thin engine radiator sits behind each blue cooler.

| | center | each side |
|---|---|---|
| place | between the front rails, behind the bumper beam | between rail and fender, ahead of the wheel, turned 66° |
| engine radiator | 580 x 460 x 74 mm, coolant crosses twice | 385 x 340 x 18 mm, coolant crosses twice |
| in front of it | air-conditioning condenser and motor cooler | air-to-air charge cooler, 64 mm deep, one per turbocharger |
| fan | 700 Pa, 3.0 m³/s | 450 Pa, 1.4 m³/s |

Files: [`cooling.toml`](../hardware/cooling/cooling.toml),
[`cooling.py`](../hardware/cooling/cooling.py).

## What it changed

- **The body must give the radiators more air.** BMIS asked for 0.26 m² of
  opening. That is not enough on a race track, so it now asks for **0.34 m²**.
- **Charge air is cooled by air, not water.** A water loop left it about 10 °C or
  more too hot, because its radiator had to share the nose with the engine's.
- The engine gets its coolant back at **95 °C or less** in every sustained case.
  The head analysis now uses that.

## Results

<!-- results: written by hardware/cooling/cooling.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Top speed at full engine power, 35 °C: coolant back to the engine | 88 °C | at most 95 °C | yes |
| Race track, average of a lap, 35 °C: coolant back to the engine | 95 °C | at most 95 °C | yes |
| 6 % climb at gross weight, 105 km/h, 43 °C: coolant back to the engine | 73 °C | at most 95 °C | yes |
| Full torque at 3,500 rpm, 120 km/h, 25 °C: charge air | 44 °C | at most 45 °C | yes |
| Coolant pressure loss, radiators and hoses | 70 kPa | at most 100 kPa | yes |
| Charge-air pressure loss in the coolers | 4.3 kPa | at most 8.0 kPa | yes |
| Electric power for the fans | 2,764 W | at most 3,000 W | yes |
| Open area used here, of what BMIS asks of the body | 0.34 m² | at most 0.34 m² | yes |
| Room in the opening zone above and below the bumper beam | 0.39 m² | at least 0.34 m² | yes |
| Center unit: length, with fan and tanks | 167 mm | at most 195 mm | yes |
| Center unit: width, with fan and tanks | 640 mm | at most 644 mm | yes |
| Center unit: height, with fan and tanks | 460 mm | at most 475 mm | yes |
| Side unit: length, with fan and tanks | 364 mm | at most 370 mm | yes |
| Side unit: width, with fan and tanks | 259 mm | at most 270 mm | yes |
| Side unit: height, with fan and tanks | 445 mm | at most 450 mm | yes |

| case | engine heat, kW | coolant back, °C | coolant out, °C | charge air, °C | cooling air, kg/s | fans, W |
|---|---|---|---|---|---|---|
| Top speed at full engine power, 35 °C | 210 | 88 | 96 | 55 | 8.1 | 0 |
| Race track, average of a lap, 35 °C | 136 | 95 | 100 | 55 | 4.1 | 2,710 |
| 6 % climb at gross weight, 105 km/h, 43 °C | 50 | 73 | 75 | 58 | 3.2 | 2,729 |
| Full torque at 3,500 rpm, 120 km/h, 25 °C | 124 | 85 | 90 | 44 | 3.6 | 2,764 |
| Full power at 200 km/h, 25 °C | 210 | 98 | 106 | 47 | 5.3 | 2,026 |

| also computed | value |
|---|---|
| Share of full engine power that can be held at 200 km/h, 25 °C | 96 % |
| Aluminum in all the cores | 14 kg |

| what could go wrong (race track) | coolant back |
|---|---|
| as designed | 95 °C |
| radiators move 15 % less heat | 104 °C |
| duct losses twice as high | 100 °C |
| opening of 0.26 m², as BMIS asked before | 98 °C |
| fans off | 105 °C |
| engine at 75 % of its full heat instead of 65 % | 103 °C |

<!-- end of results -->

Two cases carry no requirement of their own. Full power at 200 km/h happens
while accelerating, not for minutes on end. On a hot day the charge air gets
about 10 °C warmer than the engine's design point, and the controller must then
cut torque to avoid knock; the [cylinder model](cylinder.md) shows how much.

## How it works

The air flow is where ram pressure plus fans equal the losses through the
opening, the cores and the way out. Heat transfer on the air side follows
[Chang and Wang's louvered-fin formula](https://doi.org/10.3390/en10060823), and
the friction formula is by the same group.

## What is uncertain

- **The race-track case has no margin**, and it rests on an assumption: that the
  engine averages 65 % of its full heat over a lap.
- **The duct losses are estimates.** They need a flow simulation of a real nose,
  and each brand's fascia changes them.
- The bumper beam covers the middle of the opening zone, so nearly all the free
  area above and below it is needed.
- The side units leave 4 to 11 mm of clearance. Their ducts, hoses and brackets
  aren't drawn, and the units haven't been checked against the upper crash rails.
- The radiators are thicker than the 90 mm crushed stack in the
  [safety cell's](safety-cell.md) crash estimate only before crushing. They are
  mostly air, but how flat they get needs a crush test.
- Not included: extra drag from the cooling air, the gearbox oil cooler, the
  battery's cooling, and heat soak after a hard run.
