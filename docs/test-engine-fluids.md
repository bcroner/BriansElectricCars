# The test engine's oil and water circuits: detailed drawings

Part of the [test engine's drawings](test-engine.md), sheets TE-131 to TE-134.

Status: for review, not approved for manufacture. Flows come from formulas for
bearings, nozzles and pipes. None has been measured.

Files: [`fluids.toml`](../hardware/test_engine/fluids.toml) has the sizes and
assumptions, [`fluids.py`](../hardware/test_engine/fluids.py) the calculations,
parts and checks.

| drawing | part |
|---|---|
| TE-131 | oil circuit, with what to measure and what stops the engine |
| TE-132 | piston cooling jet |
| TE-133 | oil manifold |
| TE-134 | water circuits of head and block |

## How it works

* **Pumps, tanks, coolers and filters stand beside the engine** and are bought in. Each
  pump has its own motor, so oil and water flow before the crank turns and after
  it stops.
* **Oil at 5 bar** goes to a manifold and from there through separate hoses to the main
  bearings, the piston jet, the gears, the camshafts and the lash adjusters.
* **The piston jet** squirts 6 L/min up into the piston's oil gallery. It hangs from the
  crankcase's roof and reaches in between the counterweights and the piston.
* **The gears** get seven 1 mm jets from drillings inside the front cover, one at each
  place where teeth meet.
* **A second oil pump** empties the sump, at two and a half times the flow that comes in,
  because it also draws air. The head's oil runs down two hoses by itself.
* **Head and block have separate water circuits,** so the heat into each can be
  measured. A throttle after the head's outer space keeps it 61 kPa above the space round
  the spark plug. That pushes 20 L/min through the four small passages.

## What changed in other parts

* **TE-101, piston:** the note for the oil gallery's two holes was wrong. They are at x 19, y 28
  and x -19, y -28, as in the 3D model. The jet aims at the first.
* **TE-109, crankcase:** a hole for the piston jet.
* **TE-112, gears:** the screws that hold the balance shaft gears must be countersunk. Raised
  heads would have touched the front cover.
* **TE-114, front cover:** the gears' oil drillings, on a new sheet 2.
* **TE-117, sump:** a larger outlet, G1, and two inlets for the head's oil.

All five are now issue B. Don't use issue A.

## Checks

<!-- results: written by hardware/test_engine/fluids.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Main bearings: oil warms by, tightest clearance | 37 K | at most 45 K | yes |
| Big end: oil warms by, tightest clearance | 31 K | at most 45 K | yes |
| Oil pressure left where the crank's drilling comes nearest the axis, at the pressure that stops the engine | 110 kPa | at least 50 kPa | yes |
| Piston gallery: oil warms by | 30 K | at most 40 K | yes |
| Piston jet: speed over the piston's fastest, at 6,500 rpm | 1.05 | at least 1.00 | yes |
| Piston jet: off the gallery's inlet hole | 0.00 mm | at most 0.20 mm | yes |
| Piston jet: gap to moving parts | 1.6 mm | at least 1.5 mm | yes |
| Piston jet: gap to liner and block | 1.0 mm | at least 0.9 mm | yes |
| Piston jet: natural frequency over four times the crank's speed | 6.6 | at least 1.5 | yes |
| Gear jets: steepest angle | 18 ° | at most 20 ° | yes |
| Front cover: thinnest metal round the oil drillings | 2.5 mm | at least 1.8 mm | yes |
| Oil: fastest in a pressure line | 4.6 m/s | at most 6.0 m/s | yes |
| Oil: speed in the scavenge port | 1.6 m/s | at most 1.8 m/s | yes |
| Head's drains: what they carry over what comes in | 2.2 | at least 2.0 | yes |
| Water: speed in the head's inlet | 7.1 m/s | at most 8.0 m/s | yes |
| Water: lowest pressure in the head, absolute | 220 kPa | at least 200 kPa | yes |
| Water: highest pressure in the head, absolute | 326 kPa | at most 400 kPa | yes |
| Water: throttle after the outer space has to take | 24 kPa | at least 15 kPa | yes |
| Liner: hottest inside surface | 199 °C | at most 200 °C | yes |
| Block: heat into the water, hottest zone | 0.41 MW/m² | at most 1.00 MW/m² | yes |

| oil goes to | enters at | L/min at 5 bar, tight and loose clearances |
|---|---|---|
| front main and big end | G1/4, crankcase top, front | 1.5 to 2.5 |
| rear main | G1/4, crankcase top, rear | 0.9 to 1.6 |
| piston jet | G1/8, on the jet | 6.2 to 6.2 |
| gears, left | G1/8, front cover, left | 5.5 to 5.5 |
| gears, right | G1/8, front cover, right | 4.1 to 4.1 |
| camshafts | 2 x G1/8, rear end plates | 1.0 to 2.8 |
| lash adjusters and rollers | 2 x G1/8, head's front | 0.6 to 0.6 |
| **all** | manifold | **20 to 23** |

| the stand must give | value |
|---|---|
| oil pressure pump | 30 L/min at 5 bar, driven by its own motor |
| scavenge pump | 58 L/min of oil and air |
| oil tank | 15 L of oil in it, as much air above |
| oil cooler and heater | 9 kW out of the oil; keeps it at 90 °C |
| head's water pump | 80 L/min against 146 kPa |
| block's water pump | 60 L/min against 79 kPa |
| water, each circuit | 95 °C into the head, 80 °C into the block; coolers for 15 kW each; 2.1 bar absolute at the return header |

| also computed | value |
|---|---|
| piston jet | 6.2 L/min, 32 m/s; its arm costs 63 kPa |
| crank's drilling | takes 190 kPa to pass 16 mm from the axis, gives 528 kPa at the pin |
| bearings' heat: each main, big end | 0.9 kW, 0.4 kW |
| throttle after the head's outer space | 24 kPa at 60 L/min: Kv 7.4 |
| water warms by, in head and block | 1.8 and 1.3 K |
| water round the liner | 0.69 m/s; liner 150 °C outside in its hottest zone, 199 °C inside |

| gear jet | leaves the drilling at y, z | aims at y, z on the gears' front face | angle |
|---|---|---|---|
| crank to idler right | -40.5, 8.3 | -39.3, 8.3 | 5° |
| idler right to first right | -97.5, -26.0 | -97.7, -26.0 | 1° |
| idler right to second right | -103.8, 41.4 | -104.1, 41.4 | 1° |
| crank to idler left 1 | 40.5, 10.7 | 39.0, 9.5 | 8° |
| idler left 1 to idler left 2 | 96.7, 19.2 | 96.5, 20.6 | 6° |
| idler left 2 to first left | 124.5, -17.4 | 120.4, -17.9 | 18° |
| idler left 2 to second left | 118.0, 41.5 | 120.7, 41.8 | 12° |

<!-- end of results -->

## Limits

* **How much of the jet gets into the piston is assumed,** 60 %. Measure it on a bench before
  the engine fires. At high speed the piston outruns the jet for part of each turn.
* The liner's heat is assumed at 5 kW, twice as dense in the hottest zone. On that basis the liner
  is only just cool enough inside.
* The gaps round the piston jet are small, 1.0 to 1.7 mm. Check each one while turning the
  crank by hand.
* Bearing flows assume round, stiff bearings and steady loads. The bearing maker's own
  calculation comes first.
* Heat from gears, roller bearings and stirred oil is a guess, 2 kW.
* The head's water flows carry the limits described [with the head](test-engine-head.md#limits).

**Safety:** hot oil and hot water under pressure burn people, and oil on the exhaust catches
fire. Shield the hoses, and fit fire suppression before the first firing.
