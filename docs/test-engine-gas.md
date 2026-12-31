# The test engine's intake, exhaust and back-pressure valve: detailed drawings

Part of the [test engine's drawings](test-engine.md), sheets TE-135 to TE-141.

Status: for review, not approved for manufacture. Everything here is calculated.
Nothing has been measured.

Files: [`gas.toml`](../hardware/test_engine/gas.toml) has the sizes and assumptions,
[`gas.py`](../hardware/test_engine/gas.py) the calculations, parts and checks, and
[`waves.py`](../hardware/test_engine/waves.py) the pressure waves.

| drawing | part |
|---|---|
| TE-135 | intake and exhaust on the engine |
| TE-136 | air and exhaust circuit, with what to measure and what stops the engine |
| TE-137 | intake adapter and its gasket |
| TE-138 | intake tank |
| TE-139 | exhaust collector and its gasket |
| TE-140 | exhaust tank with water jacket |
| TE-141 | back-pressure valve |

## How it works

* **Two tanks stand in for the turbochargers.** The [cylinder model](cylinder.md) assumes
  steady pressure at the valves. One cylinder breathes in gulps, so a 40 L tank on the
  intake and a 38 L tank on the exhaust smooth them out.
* **Intake:** shop air is dried, heated, weighed and held at the pressure each test needs.
  A short adapter with two tubes joins the head to the tank and slides in an O-ring, so the
  tank doesn't pull on the engine.
* **Exhaust:** a nickel-alloy collector joins the two ports and holds three thermocouples. The
  gas then enters the water-jacketed tank off center, swirls along its wall and cools
  to under 700 °C.
* **The back-pressure valve** is a 36 mm butterfly on top of the tank. It holds the pressure that
  the V8's turbines would make. Without power a spring opens it.

## What the pressure waves do

Even with big tanks, waves run up and down the pipes. The simulation solves pipes, tanks and
cylinder together. With steady pressure it agrees with the cylinder model within 1 %.

* **Intake:** at the same tank pressure the engine would draw about 9 % more air at 6,500 rpm. The
  table gives the lower tank pressure that puts it right. From 1,500 to 3,500 rpm the waves
  change the air by 2 % or less.
* **The adapter had to be short.** With 90 mm more the engine would draw 14 % more air already at
  6,000 rpm. An injector under the ports and the cam housing above leave little room.
* **Exhaust:** its length hardly matters. The burned gas left in the cylinder stays within
  0.4 points of the model.

## What it means for the V8

The gas should read about 1,050 to 1,080 °C at the thermocouples when the model says 1,010 to
1,030 °C for the V8's turbine inlet. The model takes off 90 °C for heat lost on the way; this
short, wrapped pipe loses only about half of that.

**That 90 °C is an assumption, and the turbine's limit is 1,030 °C.** If the V8's manifolds lose as
little as this pipe, its turbines would be about 50 °C too hot at full torque, and torque would
have to come down. The test engine can measure the gas. The V8's manifolds then need
a heat calculation of their own.

## What changed in other parts

* **TE-118, cylinder head, is now issue C.** The flange screws moved outward. Before, the pipes would
  have covered the top ones, and only 1.8 mm was left to seal beside the intake ports. The
  intake face is now flat up to 76 mm above the head's joint. Don't use issue B.

## Checks

<!-- results: written by hardware/test_engine/gas.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Air per cycle against the cylinder model, tank pressure set for it | 0.1 % | at most 1.0 % | yes |
| Exhaust gas left behind against the cylinder model | 0.3 points | at most 1.0 points | yes |
| Intake tank: pressure swing in a cycle | 1.4 % | at most 5.0 % | yes |
| Exhaust tank: pressure swing in a cycle | 4.7 % | at most 5.0 % | yes |
| Shop air: pressure needed | 2.78 bar abs | at most 3.40 bar abs | yes |
| Shop air: flow needed | 54 g/s | at most 100 g/s | yes |
| Relief valve over the highest tank pressure | 0.43 bar | at least 0.15 bar | yes |
| Intake tank: highest stress at 6 bar gauge, test pressure 1.5 times that | 52 MPa | at most 83 MPa | yes |
| Collector: wall under its blanket | 1,056 °C | at most 1,100 °C | yes |
| Collector: flange | 695 °C | at most 750 °C | yes |
| Collector: heat its flange gives the head, share of all the head's heat | 7 % | at most 10 % | yes |
| Collector: stress if unburned mixture explodes | 11 MPa | at most 60 MPa | yes |
| Exhaust tank: stress if unburned mixture explodes, burst disc shut | 47 MPa | at most 123 MPa | yes |
| Exhaust tank: water pressure that would crush it, over the water's | 40 | at least 5 | yes |
| Hot pipes: growth the bellows takes up | 5.4 mm | at most 6.0 mm | yes |
| Exhaust tank: gas to the valve | 676 °C | at most 800 °C | yes |
| Exhaust tank: its water warms by | 7.4 K | at most 10.0 K | yes |
| Valve: smallest angle in use | 20 ° from closed | at least 12 ° from closed | yes |
| Valve: largest angle in use | 46 ° from closed | at most 75 ° from closed | yes |
| Valve open: exhaust pressure, share of what the test needs | 84 % | at most 85 % | yes |
| Valve: disc free all round, 300 K hotter than its body | 0.16 mm | at least 0.10 mm | yes |
| Valve: actuator's end of the stem | 72 °C | at most 90 °C | yes |
| Valve: torque of the opening spring over bushing friction | 4.9 | at least 3.0 | yes |
| Collector on the head: natural frequency over twice the crank's, 6,500 rpm | 2.6 | at least 1.5 | yes |
| Exhaust flange: screw force over the push of an explosion | 10.5 | at least 2.0 | yes |
| Closest to anything that stands still (intake adapter, injector) | 1.5 mm | at least 1.4 mm | yes |
| Closest to belt and pulleys (intake tank, intake cam pulley) | 13.0 mm | at least 10.0 mm | yes |
| Parts that touch: shared space | 0 mm³ | at most 5 mm³ | yes |

| rpm | set the intake tank to, bar abs | exhaust tank, bar abs | extra air the waves would give at the V8's pressure | exhaust gas left behind, here and in the model | gas at the thermocouples, °C | turbine inlet of the V8 in the model, °C | gas to the valve, °C | valve open, ° |
|---|---|---|---|---|---|---|---|---|
| 1,500 | 1.31 | 1.25 | -2 % | 4.1 and 4.1 % | 996 | 911 | 490 | 20 |
| 2,000 | 1.88 | 1.52 | -1 % | 3.1 and 3.1 % | 1069 | 1023 | 578 | 25 |
| 3,000 | 2.07 | 1.65 | 0 % | 3.5 and 3.4 % | 1081 | 1022 | 628 | 33 |
| 3,500 | 2.18 | 1.72 | 0 % | 3.5 and 3.5 % | 1079 | 1029 | 645 | 36 |
| 4,000 | 2.13 | 1.75 | +3 % | 3.4 and 3.7 % | 1076 | 1022 | 654 | 39 |
| 5,000 | 2.15 | 1.82 | +4 % | 4.1 and 4.1 % | 1067 | 1015 | 668 | 43 |
| 6,000 | 2.08 | 1.87 | +7 % | 4.6 and 4.7 % | 1062 | 1003 | 676 | 46 |
| 6,500 | 1.96 | 1.83 | +9 % | 4.9 and 5.1 % | 1049 | 986 | 671 | 46 |

| the stand must give | value |
|---|---|
| air | 3.4 bar, 54 g/s, dry to -20 °C dew point, oil free, filtered to 1 µm, 45 °C |
| water for the exhaust tank | 60 L/min at 80 °C; it takes up 27 kW |
| exhaust duct | 58 g/s at up to 676 °C, under 3 kPa above the room's pressure |

| also computed | value |
|---|---|
| pipe from the valves to the tank: intake, exhaust | 166 and 409 mm |
| tanks: intake, exhaust | 40 and 38 L |
| highest pressure in the exhaust port, just after the valves open | 4.9 bar abs |
| collector's wall, flange | 1056 and 695 °C |
| pressure of an explosion in the exhaust, assumed | 15 bar abs |

<!-- end of results -->

## Limits

* **The waves are calculated in one dimension.** Bends, the merging of the two exhaust pipes and
  the noise of the valves are simplified. Check against the fast pressure sensors in both pipes.
* **Heat is estimated,** in the collector, its flange and the tank. The flange gives the head about 7 %
  more heat than [its own analysis](test-engine-head.md) counted. That should warm the metal behind
  the flange by about 10 °C.
* **The injector isn't chosen yet.** It may reach 92 mm from its tip, or it will touch the adapter.
* **An explosion of unburned fuel is assumed to reach 8 times the starting pressure.** The tank's
  maker has to confirm that both tanks meet the pressure vessel rules where they will run.
* The bellows, burst disc, relief valve and actuator are bought in. Their makers' ratings decide.

**Safety:** the collector glows at about 1,050 °C. Exhaust gas is poisonous: run only with extraction,
a carbon monoxide alarm and nobody in the room.
