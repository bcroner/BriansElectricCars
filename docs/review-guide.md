# Review guide

For engineers who want to check the designs. It lists where they are most likely to be wrong, so that you
can start there.

**What you are looking at:** first concepts and hand-size calculations, made with an AI assistant and
checked by scripts. The scripts show that the parts agree with each other and with the formulas used. They
don't show that the formulas are enough. No licensed engineer has reviewed any of it, and nothing has been measured.

Report what you find with the [design finding form](https://github.com/bcroner/BriansElectricCars/issues/new?template=design-finding.yml).

## Most important first

| # | problem or doubt | why it matters | where |
|---|---|---|---|
| 1 | **The flywheel enclosure is not proven.** Its first-blow margin is 1.5, from a method fitted to other rotors | people near the test engine | [test stand](test-engine-stand.md) |
| 2 | **Offset, small-overlap and vehicle side crashes haven't been calculated.** Nor have airbags, belts, joints or welds | occupants | [safety cell](safety-cell.md) |
| 3 | **The rear crash has 6 % of energy in hand** before the battery, and rests on an assumed share taken by the barrier | battery fire | [safety cell](safety-cell.md) |
| 4 | **The V8's head studs are not enough.** Inner cylinders share theirs, which leaves about 1.4 to 1.6 times the gas load | gasket leaks; the head and block change with it | [V8](engine.md), [head joint](test-engine-joint.md) |
| 5 | **The head's alloy has no published strength at the temperature it runs at** | the head can't be made until samples pass | [alloy tests](head-alloy-tests.md) |
| 6 | **Knock decides the torque.** 820 Nm on 91 AKI rests on a model checked against one production engine | the whole output | [cylinder](cylinder.md) |
| 7 | **Turbine inlet is 1,029 °C of 1,030 allowed,** if the exhaust ports and manifolds lose 90 °C. If they lose less, it is too hot | turbocharger life | [cylinder](cylinder.md), [test engine's exhaust](test-engine-gas.md) |
| 8 | **Track cooling has no margin,** and assumes the engine averages 65 % of its full heat | engine life | [cooling](cooling.md) |
| 9 | **The gearbox has no bearings, shafts, hydraulics or ISO 6336 ratings yet.** It has no reverse gear, and its 3 to 4 shift changes two elements | whether it can be built | [gearbox](gearbox.md) |
| 10 | **Handling isn't modelled,** and neither are bushings or fatigue in the links | stability | [suspension](suspension.md) |
| 11 | **No patent search has been done** | anyone who builds it | all |

## Results that only just pass

These pass their own checks with almost nothing to spare. Several limits were chosen by this project, so please
question the limits too.

| result | calculated | limit | where |
|---|---:|---:|---|
| turbine inlet temperature, detailed cylinder model | 1,029 °C | 1,030 °C | [cylinder](cylinder.md) |
| cooling on a race track: coolant back to the engine | 95 °C | 95 °C | [cooling](cooling.md) |
| charge air at full torque | 44 °C | 45 °C | [cooling](cooling.md) |
| cylinder head: strain, cold to full load | 0.38 % | 0.40 % | [piston and head](piston-and-head.md) |
| cylinder head: fatigue safety, if the alloy proves its strength | 1.52 | 1.50 | [piston and head](piston-and-head.md) |
| piston: hottest metal | 476 °C | 480 °C | [piston and head](piston-and-head.md) |
| test engine's liner: hottest inside surface | 199 °C | 200 °C | [oil and water](test-engine-fluids.md) |
| test engine's studs: clamp over the gas load | 2.50 | 2.50 | [head joint](test-engine-joint.md) |
| gearbox mass, from estimates | 192 kg | 195 kg | [gearbox](gearbox.md) |
| front crash rail: bending in its step | 0.93 of strength | 1.00 | [safety cell](safety-cell.md) |
| supercar: torsional stiffness | 30.6 kNm/deg | 30.0 kNm/deg | [supercar](supercar.md) |

## Assumptions to attack

* **Crash:** 230 kN through the engine and subframe, 45 kN for each upper rail, 200 mm of engine travel, and 25 % of
  the rear crash energy taken by the barrier.
* **Combustion:** wall heat scaled up by 1.6 to match the fuel use of similar engines.
* **Piston cooling:** 60 % of the oil jet is caught.
* **Liner:** 5 kW of heat, twice as dense in the hottest zone.
* **Masses:** apart from the parts that have CAD, a list of estimates.
* **Tires:** 1.1 of grip in the SUV's launch, 1.2 in the sedan's.

Each page ends with its own limits, most of them under "Limits", "Not done" or "Notes".

## Check our work

Every result table is written by a script, from a `.toml` file with the sizes and assumptions. Change a number, run
the script, and see what fails. Python 3.11 or newer; most design scripts also need `pip install cadquery matplotlib`.

```
python3 hardware/safety_cell/safety_cell.py
python3 hardware/engine_v8/cylinder.py
python3 hardware/gearbox/gearbox.py
```

The [automatic checks](../.github/workflows/ci.yml) run the same scripts for every pull request.

## A useful finding

1. Where: page, drawing number or file.
2. What is wrong, and what would happen because of it.
3. How you know: a standard, a calculation, a test, or experience. Experience counts.
4. What you would do instead, if you know.
