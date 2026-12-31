# Open V8, concept v0.1

A 4.0 L twin-turbo V8 designed for the
[powertrain interface](powertrain-interface.md): 485 kW (650 hp) and 820 Nm on
91 AKI gasoline. The [cylinder](cylinder.md) has been worked out in more detail
than the rest.

Status: concept. These are first-order calculations and layout CAD. There are
no manufacturing drawings, and nothing has been built or run.

![The open V8](../hardware/engine_v8/out/open_v8.png)

## Design

| | |
|---|---|
| layout | 90° V8, cross-plane crank, turbochargers and catalysts in the V |
| bore, stroke, rod | 86 x 86 x 148 mm, 3,996 cm³ |
| bore spacing | 96 mm |
| compression ratio | 8.6 |
| valves | 4 per cylinder: 34 mm intake, 28.5 mm exhaust |
| crank | 65 mm mains, 56 mm pins, nitrided forged steel, 21.8 kg |
| fuel | direct injection, with port injection for low load |
| sump | main bowl behind the front half-shaft, leaving room for the shaft and the steering rack |

Files: [`engine.toml`](../hardware/engine_v8/engine.toml) (every dimension),
[`engine.py`](../hardware/engine_v8/engine.py) (calculations and CAD),
[`open_v8.step`](../hardware/engine_v8/out/open_v8.step) and
[`open_v8.toml`](../hardware/engine_v8/open_v8.toml) (for `ptis_check`).

## Results

<!-- results: written by hardware/engine_v8/engine.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Displacement | 3,996 cm³ | at most 4,000 cm³ | yes |
| Speeds at which the target torque is reached without modelled knock | 8 of 8 | at least 8 of 8 | yes |
| Highest cylinder pressure | 116 bar | at most 130 bar | yes |
| Turbine inlet temperature | 1,001 °C | at most 1,030 °C | yes |
| Compressor pressure ratio | 2.51 | at most 3.00 | yes |
| Heat to coolant and oil (PTIS) | 210 kW | at most 250 kW | yes |
| Heat to the charge-air coolers (PTIS) | 44 kW | at most 110 kW | yes |
| Fuel flow (PTIS) | 164 L/h | at most 220 L/h | yes |
| Mean piston speed at maximum speed | 20.1 m/s | at most 21.5 m/s | yes |
| Intake Mach index at peak power | 0.44 | at most 0.55 | yes |
| Rod bearing pressure | 71 MPa | at most 100 MPa | yes |
| Rod compression, safety factor on yield | 2.33 | at least 1.80 | yes |
| Rod tension at maximum speed, safety factor on fatigue | 3.29 | at least 1.80 | yes |
| Crank fillet, safety factor on fatigue | 1.50 | at least 1.30 | yes |
| Head bolt clamp over gas force | 3.18 | at least 2.70 | yes |
| Free primary force, share of one cylinder's | 0.000 | at most 0.010 | yes |
| Free secondary force, share of one cylinder's | 0.000 | at most 0.010 | yes |
| Primary couple: variation over a turn (constant means counterweights cancel it) | 0.00 % | at most 1.00 % | yes |
| Engine module mass (PTIS) | 263 kg | at most 275 kg | yes |

| rpm | torque, Nm | power, kW | manifold, bar abs. | 50 % burned, ° after TDC | peak pressure, bar | fuel, L/h | g/kWh | turbine inlet, °C | coolant heat, kW |
|---|---|---|---|---|---|---|---|---|---|
| 1,500 | 550 | 86 | 1.71 | 19 | 69 | 29 | 246 | 945 | 52 |
| 2,000 | 680 | 142 | 2.05 | 21 | 78 | 46 | 242 | 992 | 70 |
| 3,000 | 775 | 243 | 2.21 | 17 | 95 | 76 | 234 | 990 | 106 |
| 3,500 | 820 | 301 | 2.32 | 17 | 100 | 94 | 233 | 1001 | 124 |
| 4,000 | 820 | 343 | 2.29 | 14 | 106 | 106 | 231 | 989 | 142 |
| 5,000 | 820 | 429 | 2.30 | 11 | 114 | 133 | 230 | 987 | 176 |
| 6,000 | 772 | 485 | 2.22 | 8 | 116 | 157 | 241 | 984 | 206 |
| 6,500 | 713 | 485 | 2.10 | 8 | 108 | 164 | 253 | 988 | 210 |

<!-- end of results -->

## What the numbers rest on

* **Combustion** is a single-zone model with Woschni wall heat and the Douaud
  and Eyzat knock correlation. Wall heat is scaled up by 1.6 so that fuel use
  lands where engines of this kind usually do. That makes output plausible,
  not proven.
* **Knock is the main doubt.** The [cylinder model](cylinder.md), which computes
  the trapped gas and its temperature, is stricter than this one. A
  single-cylinder test engine has to confirm the torque before anything else
  is spent.
* **The turbine is close to its limit** of 1,030 °C, which already needs a
  high-nickel housing. Full torque is 820 Nm from 3,500 rpm because of that and
  of [knock on the hot steel piston](piston-and-head.md); the electric motor
  fills in below.

## Next

The [powertrain plan](powertrain-plan.md) starts with a single-cylinder test
engine.

## Known problem: head studs

The check above counts four studs per cylinder. In a row of cylinders the studs
between neighbors are shared, so with the layout used so far an inner cylinder has
the force of only two: 1.6 times the gas load, not 3.2. The gasket could leak. The V8 needs
more or stronger studs, found while drawing the
[test engine's studs](test-engine-joint.md). The test engine has four of its own.

## Not done

Flow-tested ports, cam drive, full cooling circuit, lubrication, turbocharger selection, torsional vibration, block stress
analysis, controller software, emissions and durability.
