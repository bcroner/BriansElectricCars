# Piston and cylinder head: temperature and stress

Part of stage E1 of the [powertrain plan](powertrain-plan.md). A 3D
finite-element analysis of the open V8's two hottest parts, at full power.

Status: concept. Calculated, not tested. The [cylinder design](cylinder.md)
before this used one-line estimates for both temperatures; this replaces them.

![Temperatures of the piston and head](../hardware/engine_v8/out/piston_and_head_temperature.png)

Metal temperature at full power, 6,500 rpm. Left: a quarter of the piston.
Right: half of one cylinder's part of the head, seen from below. The two color
scales differ.

![The head and piston, cut open](../hardware/engine_v8/out/head_section.png)

The same parts cut open, as drawn for the test engine, with the piston at 40° after
top dead center.

Files: [`fea.toml`](../hardware/engine_v8/fea.toml),
[`fea.py`](../hardware/engine_v8/fea.py),
[`test_fea.py`](../hardware/engine_v8/test_fea.py).

The test engine's head has since been
[analyzed again exactly as drawn](test-engine-head.md#heat-and-stress-at-full-power).
It runs cooler than the simple shape here, 226 °C on the flame face, and has a
fatigue safety of 1.51. That now counts the bending from the head studs, which
this page leaves out. The same head in the V8's row falls to about 1.3 near the
chamber and 1.1 higher up, so the V8's own head needs another round.

## What it changed

- **The piston was too hot.** The one-line estimate gave 466 °C at the crown.
  The first 3D result was 573 °C, against a 480 °C limit for the steel. The oil
  gallery moved closer to the crown's edge and grew, and the crown got a
  0.3 mm ceramic coating.
- **The engine lost torque.** A steel piston with ceramic on it has a hot
  surface, which heats the charge and brings on knock. The knock model had
  assumed 267 °C. With the calculated surface temperature, and the benchmark
  engine's own pistons set to a realistic 347 °C, **the V8 holds 820 Nm instead
  of 900**. Power stays at 485 kW.
- **The passage between the exhaust valves couldn't be made.** At 5 mm it left
  0.85 mm of metal to each port. It is now 3.5 mm, with matching passages
  between the intake valves and between intake and exhaust.
- **The head gets the coolant first**, at 98 °C on average. The
  [radiators](cooling.md) are sized to send it back at 95 °C or less in
  sustained driving.
- **The sharp corner at the passage between intake and exhaust valves is gone.**
  The first design opened into a pocket whose corners concentrated stress. The
  passage now runs straight through from cylinder to cylinder, and the metal
  around it was checked with a finer mesh.
- **The design pressure is 130 bar, not 140.** The finer mesh put the head's
  fatigue safety at 1.29 to 1.30 with 140 bar, against 1.30 required. At 820 Nm the
  engine models peak at 116 bar, so the controller can hold a lower limit. It helped the
  piston clearly and the head hardly at all: heat, not pressure, stresses the head.
- The piston is heavier than assumed: 0.73 kg with pin and rings, not 0.56 kg.
  The rod, bearing and balance checks were rerun with it and still pass.

## Results

<!-- results: written by hardware/engine_v8/fea.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Piston: hottest metal, crown edge | 476 °C | at most 480 °C | yes |
| Piston: mean surface the gas sees, as the knock model assumes | 612 °C | at most 617 °C | yes |
| Piston: top ring groove | 262 °C | at most 300 °C | yes |
| Piston: fatigue safety, crown and oil gallery | 1.47 | at least 1.30 | yes |
| Piston: fatigue safety, pin bosses and skirt | 1.56 | at least 1.30 | yes |
| Piston: mass without pin and rings | 571 g | at most 590 g | yes |
| Head: hottest metal on the flame face | 240 °C | at most 250 °C | yes |
| Head: fatigue safety around the chamber, if the alloy proves its listed strength | 1.52 | at least 1.50 | yes |
| Head: local strain, cold to full load | 0.38 % | at most 0.40 % | yes |

| also computed | piston | head |
|---|---|---|
| heat from the gas, kW per cylinder | 5.0 | 5.8 |
| hottest metal at the oil or water side, °C | 352 (oil gallery) | 217 |
| metal below the required safety, at sharp corners, mm³ | 0.6 | 1.1 |
| elements in the model | 60,429 | 77,310 |

| head alloy | conducts heat, W/mK | hottest metal, °C, of its limit | fatigue safety | strain, % | yield at 175 °C, MPa | yield needed for 1.5 |
|---|---|---|---|---|---|---|
| printed Al-Fe-Zr | 187 | 240 of 250 | 1.52 | 0.38 | 225 | 220 |
| cast AlSi7Mg + Cu, T7 | 165 | 249 of 250 | 1.24 | 0.39 | 171 | 219 |
| printed Al-Mn-Ni-Cu-Zr | 125 | 273 of 260 | 1.44 | 0.42 | 272 | 286 |
| printed Al-Cu-Ag-Mg (A205) | 125 | 273 of 200 | 1.75 | 0.42 | 332 | 275 |

| does the mesh matter? | elements 1.4 times larger | as reported |
|---|---|---|
| piston crown, °C | 476 | 476 |
| piston fatigue safety | 1.47 | 1.46 |
| head flame face, °C | 240 | 240 |
| head fatigue safety | 1.64 | 1.52 |
| head strain, % | 0.35 | 0.38 |

<!-- end of results -->

## The head's alloy

The usual cast alloy isn't good enough here. The check before used the strength
it shows after repeated loading. With its ordinary
[measured yield strength](https://pmc.ncbi.nlm.nih.gov/articles/PMC7085052/),
158 MPa at 200 °C, the head falls short of even the old target of 1.3. The head
now has to reach 1.5.

| candidate | for | against |
|---|---|---|
| **printed Al-Fe-Zr** (AA8A61.50, sold as Aheadd CP1), chosen | [conducts heat better, 187 W/mK](https://www.sciencedirect.com/science/article/abs/pii/S1359646222003748), so the head runs cooler; [said to be stable to 300 °C](https://www.objective3d.com.au/wp-content/uploads/2025/04/mds5144.pdf); no quenching | **no published strength between 150 and 250 °C was found** |
| printed Al-Mn-Ni-Cu-Zr (Aheadd HT1), reserve | [strength measured hot: 270 MPa at 200 °C, 216 at 250](https://www.hannovermesse.de/apollo/hannover_messe_2022/obs/Binary/A1143438/1143438_03162530.pdf) | conduction isn't published. It needs about 145 W/mK to stay under its limit |
| printed Al-Cu-Ag-Mg (A205) | [strongest: 311 MPa at 200 °C](https://additivemanufacturingllc.com/wp-content/uploads/2023/03/A205.pdf.pdf) | its makers give 190 to 200 °C as the limit, and this head runs hotter |
| cast AlSi7Mg + Cu | proven in production heads | too weak, as above |

Printing also makes the 3.5 mm passages possible. They can't be drilled, because
the spark plug wells are in the way, and a casting core that thin breaks easily.

**The chosen alloy must prove these values on printed, aged and machined
coupons, after 500 hours at 250 °C, before any head is made:**

| property | at | at least |
|---|---|---|
| yield strength | 175 °C | 225 MPa |
| yield strength | 250 °C | 150 MPa |
| fatigue strength, fully reversed, 10⁸ cycles | 175 °C | 77 MPa |
| heat conduction | 100 to 250 °C | 180 W/mK |

The [samples, drawings and request for a lab](head-alloy-tests.md) are ready.
If it falls short, the same tests on the reserve alloy decide. If neither
passes, the engine's output has to come down.

Every printed head also needs hot isostatic pressing or proof that it isn't
needed, a CT scan for pores and trapped powder, a flow check of each passage and
a pressure test.

The powders are commercial products and may be patented. The head's design stays
under this project's license, but check before making the powder yourself.

## Why not an aluminum piston

Aluminum pistons run cooler at the surface and would win back some torque, but
the versions tried here reached 385 °C and about 40 % of the needed fatigue
safety at 140 bar. Production engines of this output do use aluminum, so a
better design, or a gentler real heat load, may allow it. The test engine's
piston temperature measurement decides.

## How it works

- Heat first: the gas side uses the cycle's average heat transfer from the
  cylinder model; oil, water, rings and ports use assumed film coefficients.
- Then stress, twice: temperature alone, and temperature with 130 bar of gas
  pressure (the model's own peak is lower). Fatigue uses the Goodman rule with
  strength at the local temperature.
- Reported safety is the value that at least 0.5 mm³ (piston) or 1 mm³ (head) of
  metal falls to. Smaller spots at sharp model corners are listed, not hidden;
  real parts need a radius there.
- The code reproduces textbook answers for heat through a slab, a pulled bar and
  a heated bar.

## Limits of this analysis

- **The head alloy's hot strength is a requirement, not a measurement.** See
  above. If the coupons miss it, the head fails this check.
- The head's fatigue safety falls as the mesh gets finer, by the amount in the
  mesh table. The weak spot is the floor of the passage between intake and
  exhaust valves.
- The wall between the piston's bowl and its oil gallery is thin, 1.2 mm at the
  narrowest. It must be held in manufacture.
- **The film coefficients and heat load are estimates.** They move the piston by
  tens of degrees. They need temperature plugs in the test engine.
- The material data are typical published values, not tests of these alloys.
- The metal is linear elastic: no yielding, creep or aging. A hot aluminum head
  does all three.
- The oil gallery's wall is hot enough to coke oil, which would insulate it.
  This needs a high oil flow and a coking test.
- Ceramic coatings on pistons can flake. This one needs an endurance test.
- Not included: piston side load, the pin's bending, inertia, casting stresses,
  valve seat inserts, and uneven coolant flow.
