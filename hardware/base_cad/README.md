# Base reference CAD (BMIS v0.4, hybrid SUV)

Reference geometry of the BriansElectricCars base for body-module designers.
It is built by [`base_reference.py`](base_reference.py) from the BMIS
hardpoint table ([`../bmis/hardpoints.toml`](../bmis/hardpoints.toml)), so
the model and the standard can't drift apart.

```
pip install cadquery
python3 base_reference.py            # writes out/, then checks the hardpoints
```

| file in `out/` | what |
|---|---|
| `bmis_reference_assembly.step` | everything below in one colored assembly: open this in any CAD program |
| `base_structure.step` | simplified outer volume of the base (floor, engine bay and crash structures, door and quarter inners, hood inner, SUV greenhouse with liftgate) with the wheelhouses cut out; a body module surrounds it and never enters it |
| `inserts.step` | the 66 BMIS hardpoint inserts, each on its group's normal |
| `wheel_envelopes.step` / `.stl` | the space the tires can occupy over full steering and suspension travel, plus margin |
| `keepouts.step` / `.stl` | charge-port and fuel-filler door swing, exhaust outlets, radar window, roof sensor bar |
| `cooling_inlet_zone.step` | where the front fascia's cooling openings must be (a requirement zone, not a keep-out) |
| `body_envelope.step` | the largest box a body module may fill |
| `view_side.svg`, `view_top.svg`, `view_front.svg` (and PNG) | drawings |

The script fails unless every hardpoint sits on the base structure (within
25 mm) and clears every keep-out volume by at least 20 mm. It caught two
hardpoints of the v0.1 table inside the wheel envelopes (moved in v0.2), and
in v0.3 a fender mount too close to the larger wheel envelope and roof
mounts off the SUV roofline (moved).

The front wheel envelope is built from published outlines in 50 mm height
steps ([`../bmis/front_wheel_envelope.json`](../bmis/front_wheel_envelope.json)),
which `hardware/suspension/suspension.py --envelope` computes from the open
suspension's real motion. The rear one is a prism widened to cover ±4° of rear
steer.

![side view](out/view_side.png)
![top view](out/view_top.png)

This is reference geometry, not production CAD. The structure is a simplified
outer volume; detailed structure, door and closure swing surfaces, and the
sensor fields of view come with the detailed base design.
