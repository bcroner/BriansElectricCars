# Generates hardpoints.toml (BMIS v0.1). Edit this script and rerun it, so that
# left and right points stay exact mirrors. Licensed CERN-OHL-S-2.0.
import os
groups = []
def g(name, size, required, max_mass, pts, desc):
    groups.append((name, size, required, max_mass, pts, desc))
def mirror(pts):  # given right-side (y>0) points, both sides
    return [(x, -y, z) for x, y, z in pts] + [(x, y, z) for x, y, z in pts]
g("front_fascia_carrier", "M10", True, 30, mirror([(-880, 450, 450), (-880, 700, 450), (-860, 300, 650)]),
  "front fascia, grille and front lamp housings carrier, on the front bumper beam and crash-rail ends")
g("hood_outer", "M8", True, 18, mirror([(-700, 550, 850), (300, 600, 1000)]), "hood outer skin, on the base's hood inner")
for side, s in (("left", -1), ("right", 1)):
    g(f"fender_{side}", "M8", True, 8,
      [(-650, s*880, 780), (-300, s*895, 860), (150, s*905, 900), (-560, s*850, 450), (480, s*905, 520)],
      f"front fender, {side}: hood ledge (3), bumper corner (1), hinge pillar behind the wheel arch (1)")
for side, s in (("left", -1), ("right", 1)):
    for door, (x0, x1) in (("front", (600, 1600)), ("rear", (1650, 2550))):
        g(f"door_outer_{door}_{side}", "M8", True, 12,
          [(x0+150, s*910, 550), (x1-150, s*910, 550), (x0+150, s*880, 950), (x1-150, s*880, 950)],
          f"{door} door outer skin, {side}, on the base's door inner")
for side, s in (("left", -1), ("right", 1)):
    g(f"quarter_{side}", "M8", True, 12,
      [(2700, s*900, 950), (3200, s*905, 900), (3700, s*880, 800), (2500, s*905, 520), (3550, s*870, 450)],
      f"rear quarter panel, {side}")
g("roof_skin", "M8", False, 14, [(x, y, 1410) for x in (1000, 1700, 2400) for y in (-560, 560)],
  "roof skin (optional: without it the base's painted roof panel is the finish)")
g("decklid_outer", "M8", True, 10, mirror([(3400, 500, 1050), (3900, 550, 950)]), "decklid outer skin, on the base's decklid inner")
g("rear_fascia_carrier", "M10", True, 30, mirror([(4000, 450, 480), (4000, 700, 480), (3980, 300, 700)]),
  "rear fascia, diffuser and rear lamp housings carrier, on the rear bumper beam")
for side, s in (("left", -1), ("right", 1)):
    g(f"sill_cover_{side}", "M8", False, 6, [(900, s*920, 250), (2200, s*920, 250)], f"sill cover, {side}")

out = []
out.append("""# BMIS v0.1 hardpoints and limits (machine-readable part of docs/body-mount-interface.md).
# Licensed CERN-OHL-S-2.0. Design targets, not validated.
#
# Coordinates (mm): origin on the ground plane at normal ride height, on the
# vehicle centre plane, at the front axle centreline. x rearward, y to the
# right, z up.

bmis_version = "0.2"
accepts = ["0.2"]       # body-module BMIS versions a base built to this file accepts

[base]
wheelbase = 3000.0
curb_mass_kg = 2150.0
cog = [1480.0, 0.0, 480.0]       # base without body module
usable_energy_kwh = 120.0
drivetrain_efficiency = 0.88     # battery to wheel, steady cruise
accessory_power_w = 1000.0

[limits]
body_mass_max_kg = 300.0
body_cog_x = [700.0, 2400.0]
body_cog_y_abs_max = 20.0
body_cog_z_max = 1000.0
vehicle_cog_z_max = 540.0         # base + body module
front_overhang = [900.0, 1100.0]  # front axle to the front-most point
rear_overhang = [950.0, 1150.0]   # rear axle to the rear-most point
width_max = 2050.0                # without mirrors
height_max = 1440.0               # at normal ride height
active_aero_power_max_w = 1500.0  # from the BMIS 48 V supply
uneven_share_factor = 1.5         # the most-loaded mount carries this times the average

# Mount allowables per fastener (N), for the fastener and the base-side insert.
[fasteners.M8]
service_shear = 1500.0
service_tension = 1000.0
crash_shear = 6000.0
crash_tension = 4000.0
[fasteners.M10]
service_shear = 2500.0
service_tension = 1600.0
crash_shear = 10000.0
crash_tension = 6500.0

# Load cases: accelerations (g) applied to each mount group's mass. "service"
# cases use service allowables, "crash" cases crash allowables (panels must stay
# attached; they carry no crash load).
[[load_case]]
name = "service: rough road"
kind = "service"
accel = [0.5, 0.5, 2.5]
[[load_case]]
name = "service: hard braking and cornering"
kind = "service"
accel = [1.2, 1.2, 1.0]
[[load_case]]
name = "crash: frontal"
kind = "crash"
accel = [20.0, 0.0, 1.0]
[[load_case]]
name = "crash: rear"
kind = "crash"
accel = [15.0, 0.0, 1.0]
[[load_case]]
name = "crash: side"
kind = "crash"
accel = [0.0, 12.0, 1.0]
[[load_case]]
name = "crash: rollover"
kind = "crash"
accel = [0.0, 4.0, 8.0]

[wheels]
rim_diameter_in = [20, 22]
bolt_pattern = "5x120"
tire_od_max_mm = 760.0
tire_width_max_mm = { front = 295.0, rear = 315.0 }

# Lamp zones: centre heights (mm above ground at normal ride height) the body
# module must keep each lamp in. Photometry and visibility angles are the
# final-stage manufacturer's FMVSS 108 work; these zones only keep the BMIS
# geometry compatible with it. Heights follow FMVSS 108's mounting-height
# limits as drafted here; check them against the current 49 CFR 571.108. "end" is where along the car the lamp must be.
[lamps]
outboard_max_from_side = 400.0    # paired lamps: lens outer edge within this of the vehicle side
pair_symmetry_mm = 25.0
""")
out.append('''
# Keep-out volumes the body module must not enter (BMIS section 7). Modelled by
# hardware/base_cad/base_reference.py; published as STEP with the base CAD.
[clearance.wheel]
tire_od_mm = 760.0
tire_width_mm = 315.0
margin_mm = 25.0                  # around the swept tire
steer_max_deg = 35.0              # front wheels, each way
bump_mm = 80.0                    # jounce above normal ride height
rebound_mm = 100.0
rear_steer_max_deg = 4.0
front_center = [0.0, 840.0, 370.0]     # y for the right side; mirrored for the left
rear_center = [3000.0, 845.0, 370.0]
[clearance.charge_port]           # SAE J3400 inlet on the left rear quarter
center = [3500.0, -905.0, 850.0]
opening_mm = [130.0, 110.0]       # length (x) by height (z) of the door opening
swing_mm = 160.0                  # outward depth kept clear for the door and the plug
[clearance.radar_window]          # front radar: no metal, metallic paint or chrome in this window
center = [-1000.0, 0.0, 500.0]
size_mm = [200.0, 180.0, 120.0]   # x depth, y width, z height
[clearance.lidar_camera]          # roof-front sensor bar is base equipment; body keeps out
center = [600.0, 0.0, 1440.0]
size_mm = [160.0, 900.0, 60.0]

# Lamp connector (BMIS section 8.2): electrical budgets per lamp module.
[lamp_connector]
pins = 8
supply_48v_max_a = 5.0
supply_12v_max_a = 3.0
command_period_ms = 20
command_timeout_ms = 200          # no command for this long: lamp enters fail-safe
response_max_ms = 50              # command to light output
[lamp_connector.power_max_w]      # rated power per lamp module, by function it carries
headlamp = 60.0
drl = 25.0
front_position = 10.0
front_turn = 20.0
tail = 10.0
stop = 25.0
rear_turn = 20.0
reverse = 20.0
chmsl = 10.0
license_plate = 5.0
''')
for fn, (lo, hi, end, paired) in {
    "headlamp": (559, 1372, "front", True), "front_turn": (381, 2108, "front", True),
    "front_position": (381, 1524, "front", True), "drl": (381, 1524, "front", True),
    "tail": (381, 1829, "rear", True), "stop": (381, 1829, "rear", True),
    "rear_turn": (381, 2108, "rear", True), "reverse": (381, 1829, "rear", False),
    "chmsl": (864, 1440, "rear", False), "license_plate": (300, 1500, "rear", False)}.items():
    req = "false" if fn == "drl" else "true"   # daytime running lamps are optional; when fitted they must be in zone
    out.append(f'[lamps.{fn}]\nheight = [{lo}.0, {hi}.0]\nend = "{end}"\npaired = {"true" if paired else "false"}\nrequired = {req}\n')
for name, size, req, mm, pts, desc in groups:
    if "fascia" in name:
        normal = [-1.0, 0.0, 0.0] if name.startswith("front") else [1.0, 0.0, 0.0]
    elif name in ("hood_outer", "roof_skin", "decklid_outer"):
        normal = [0.0, 0.0, 1.0]
    else:
        normal = [0.0, -1.0, 0.0] if name.endswith("left") else [0.0, 1.0, 0.0]
    out.append(f'[[group]]\nname = "{name}"\nfastener = "{size}"\nrequired = {"true" if req else "false"}\n'
               f'normal = {normal}\n'
               f'mass_max_kg = {float(mm)}\ndescription = "{desc}"\n'
               'points = [' + ", ".join(f"[{float(x)}, {float(y)}, {float(z)}]" for x, y, z in pts) + ']\n')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hardpoints.toml"), "w").write("\n".join(out))
print(sum(len(p[4]) for p in groups), "points in", len(groups), "groups")
