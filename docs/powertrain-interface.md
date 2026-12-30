# Powertrain Interface Standard (PTIS) v0.1

How the engine and gearbox fit the BriansElectricCars base. The base's own
[open V8](engine.md) and [open gearbox](gearbox.md) are built to it, so engine,
gearbox and body structure can be developed side by side. Improved or
alternative engines that meet it will fit too.

Status: draft design targets. Nothing here has been built or tested. The
machine-readable part is
[`hardware/powertrain/interface.toml`](../hardware/powertrain/interface.toml);
where this text and that file disagree, the file wins.
[`software/ptis_check`](../software/ptis_check/) checks an engine against it.

## 1. Who supplies what

| engine module | gearbox module | base |
|---|---|---|
| engine, turbochargers, intake, close-coupled catalysts and downpipes | P2 motor, inverter, separating clutch | mounts, subframe, tunnel |
| engine controller and its sensors | 8-speed automatic and its controller | radiators, charge-air coolers, fans |
| electric coolant pump, oil system | center coupling for the front drive | fuel supply, exhaust after the catalysts |
| adapter plate, if its flange differs | | front differential and shafts, 48 V and 12 V supply, hybrid controller |

The P2 motor starts the engine, and a DC converter on the traction battery
powers the 48 V and 12 V systems. The engine therefore carries **no
alternator, belt-driven air-conditioning compressor or power-steering pump**.

## 2. Output

| | requirement | why |
|---|---|---|
| power | at least 474 kW (636 hp) | 634 kW combined, less the motor's 160 kW |
| torque | 800 to 950 Nm | with the motor's 450 Nm, more than the 1,050 Nm combined limit |
| maximum speed | 6,000 to 7,500 rpm | gearbox range |
| engine module mass | up to 275 kg, with oil, coolant and catalysts | base mass and mount loads |
| gearbox module mass | up to 195 kg | same |

The hybrid controller limits engine and motor together to 634 kW and 1,050 Nm
at the gearbox input.

## 3. Space

![Side and top views](../hardware/powertrain/out/powertrain_views.png)

Millimetres, in BMIS coordinates: x rearward from the front axle, y right,
z up from the ground.

| zone | x | y | z |
|---|---|---|---|
| engine, lower (sump and block) | −470 to 230 | ±240 | 215 to 540 |
| engine, upper front | −470 to −150 | ±355 | 540 to 815 |
| engine, upper rear (turbochargers, catalysts) | −150 to 230 | ±355 | 540 to 860 |
| downpipes, each side | 230 to 470 | 232 to 326 | 400 to 705 |
| over the bell-housing (catalyst outlets) | 230 to 350 | ±340 | 705 to 860 |
| bell-housing and motor | 230 to 470 | ±232 | 225 to 705 |
| gearbox and center coupling | 470 to 1,150 | ±190 | 235 to 650 |

Reserved for the front drive and steering, so nothing else may enter:

| keep-out | x | y | z |
|---|---|---|---|
| half-shaft, through the sump | −60 to 60 | ±240 | 290 to 390 |
| front differential, left side | −120 to 120 | −320 to −150 | 230 to 400 |
| front propeller shaft, left side | 120 to 1,150 | −320 to −245 | 290 to 375 |
| steering rack | −230 to −150 | ±410 | 235 to 340 |

[`powertrain_reference.py`](../hardware/powertrain/powertrain_reference.py)
builds these volumes as STEP files and checks them against the BMIS reference
CAD. They clear the wheel envelopes by 89 mm and the hood inner by 42 mm.

## 4. Engine to gearbox joint

The joint plane passes through (230, 0, 470), where it meets the crank axis.
The crank axis falls 3° toward the rear, and the joint plane is square to it.

| | |
|---|---|
| bolts | 10 x M10 10.9 on a 430 mm circle |
| dowels | 2 x 12 mm on a 400 mm circle, at 100° and 265° |
| flange outside diameter | up to 460 mm |
| crank axis offset | up to 0.15 mm |
| crank flange runout | up to 0.10 mm |
| adapter plate | up to 25 mm thick, counted in the engine's space and mass |

Bolt angles are in the TOML file. The pattern fits only one way round. It is
this project's own pattern, so existing engines and gearboxes need an adapter.

## 5. Mounts

| mount | position | carries |
|---|---|---|
| engine left, engine right | (−200, ±300, 430) | weight, crash load and drive-torque reaction |
| gearbox | (950, 0, 245) | weight and crash load |

Each uses 3 x M12 10.9 bolts and must carry **20 kN in service and 60 kN in a
crash**. The load cases are the BMIS ones. Drive torque adds 8.75 kN to each
engine mount: 1,050 Nm times a first gear of up to 5.0, across 600 mm. The
[open V8](engine.md) and [open gearbox](gearbox.md) (455 kg together) reach
12.2 kN in service and 44.7 kN in a crash.

## 6. Fluids, heat and exhaust

| connection | base provides | engine must stay within |
|---|---|---|
| coolant | 400 L/min against 100 kPa outside the engine, [back at 95 °C or less](cooling.md) in sustained driving with 210 kW of heat | 250 kW of heat, 110 °C at the outlet |
| charge air | charge-air coolers | 110 kW of heat |
| fuel | 91 AKI gasoline at 600 kPa, up to 220 L/h, SAE J2044 3/8 in connector | 220 L/h |
| exhaust | particulate filter and mufflers, adding up to 35 kPa | 900 °C at the joint |

The exhaust joints are 89 mm V-bands at (470, ±280, 460), after the
close-coupled catalysts.

## 7. Electrical and control

Supplies: 48 V at up to 60 A and 12 V at up to 40 A. The hybrid controller
commands the engine over CAN FD at 500 kbit/s and 2 Mbit/s, using frames of
8 bytes or less. The messages are in
[`ptis_powertrain.dbc`](../software/ptis_check/ptis_powertrain.dbc).

| message | every | content |
|---|---|---|
| `HCM_EngineCommand` | 10 ms | mode, torque request, speed target, catalyst heating |
| `ECU_EngineStatus` | 10 ms | state, actual and available torque, speed, faults |
| `ECU_EngineThermal` | 100 ms | temperatures, oil pressure, fuel flow |
| `ECU_Identity` | 1 s | PTIS version, rated output, calibration number |

Command and engine-status frames carry a counter and a CRC. The engine controller must
also behave safely when communication fails:

* **50 ms without a valid command:** torque request goes to zero. Two valid
  commands in a row restore it.
* **250 ms:** fuel is cut, and the engine needs an Off command before it can
  restart.
* **ENABLE wire released:** fuel is cut within 10 ms, whatever the bus says.
  The crash controller and the main switch both release this wire.

[`engine_model.py`](../software/ptis_check/engine_model.py) is the reference
behaviour, with tests. These timings are proposals. They need a hazard
analysis under ISO 26262 before use.

## 8. Checking an engine

```
cd software/ptis_check
python3 ptis_check.py examples/example_v8.toml                 # conforms
python3 ptis_check.py examples/example_v8_with_mistakes.toml   # 7 errors
python3 -m unittest -v
```

Describe the engine as boxes, as installed. The example is invented to test
the checker. The [open V8](engine.md) is checked the same way, from its CAD.

## 9. What conforming does not mean

**An engine that fits is not certified.** Changing the engine creates a new
emissions certification, with its own on-board diagnostics and durability
work. An engine's certification in another vehicle doesn't carry over. It also
changes the crash behaviour of the front structure, so the base's crash work
has to be reviewed for each engine.

## 10. Open problems

1. **Front crash rails: solved on paper.** The rail now runs below the
   cylinder heads, inside the corrected wheel envelope
   ([safety cell](safety-cell.md)).
2. **Gearbox torque.** The spec asks for 1,050 Nm. HP Academy lists the
   strongest common ZF 8HP models, the 8HP90 and 8HP95, at
   [around 900 to 1,000 Nm](https://www.hpacademy.com/technical-articles/what-zf-8hp-model-is-the-best/).
   The [open gearbox](gearbox.md) is sized for 1,050 Nm.
3. **Top speed.** At the highest drag BMIS allows (1.05 m²), 196 mph needs
   about 496 kW, more than the engine makes alone. A car with that body
   couldn't hold 196 mph once the battery is low.
4. **Cooling at full power.** Rejecting all 360 kW with a 45 °C air
   temperature rise needs air moving at roughly 27 m/s (60 mph) through the
   smallest fascia opening BMIS allows. Sustained full power below high speed
   needs a cooling simulation.
5. **The tunnel.** The reference CAD has no tunnel yet. It needs about
   ±345 mm inside to pass the gearbox, propeller shaft and exhaust.
6. **Emissions rules.** The spec targets Tier 3. EPA has
   [proposed delaying Tier 4](https://www.epa.gov/regulations-emissions-vehicles-and-engines/revision-tier-4-criteria-pollutant-standards-part-1)
   from model year 2027 to 2029. Check whether that became final, and plan
   for Tier 4 either way.
