# Open 8-speed hybrid gearbox, concept v0.1

Four planetary sets and five shift elements behind a 160 kW motor, sized for
1,050 Nm at the input.

Status: concept. Nothing has been built or tested.

![Motor, planetary sets and clutch packs](../hardware/gearbox/out/open_gearbox.png)

The picture shows the motor, gears and clutch packs in their space. The drums
and shafts that join them aren't drawn yet.

## Where the layout came from

ZF's eight-speed uses the same parts count, and its
[patent family](https://patents.google.com/patent/DE502006008014D1/en) was
filed in 2005 and 2006. Rather than copy it, a computer search tried random
connections of four sets and five elements, kept those with eight useful
gears, and tested whether the shafts can nest around one axis. Of 27 layouts
found, 6 passed that test. This one had the calmest internal speeds.

**No patent search has been done on this layout.** Independent invention
doesn't avoid infringement, so a patent attorney should check it before anyone
builds or sells it.

| set | sun | carrier | ring | teeth: sun, planet, ring | planets |
|---|---|---|---|---|---|
| 1 | S | C1 | R | 32, 38, 108 | 5 |
| 2 | input | C2 | R | 54, 27, 108 | 6 |
| 3 | S | C3 | case | 56, 24, 104 | 5 |
| 4 | S | output | R4 | 39, 33, 105 | 6 |

Files: [`gearbox.toml`](../hardware/gearbox/gearbox.toml),
[`gearbox.py`](../hardware/gearbox/gearbox.py) and
[`open_gearbox.step`](../hardware/gearbox/out/open_gearbox.step).

## Results

<!-- results: written by hardware/gearbox/gearbox.py -->

| check | result | requirement | met |
|---|---:|---:|---|
| Forward gears | 8 | at least 8 | yes |
| Smallest step between gears | 1.16 | at least 1.15 | yes |
| Largest step between gears | 1.47 | at most 1.50 | yes |
| Ratio spread | 6.00 | at least 5.80 | yes |
| Layout can nest around one axis (1 = yes) | 1 | at least 1 | yes |
| Lowest gear efficiency, teeth only | 98.2 % | at least 97.5 % | yes |
| Fastest shaft over input speed | 1.46 | at most 2.00 | yes |
| Fastest planet gear on its bearing | 15,483 rpm | at most 20,000 rpm | yes |
| All planetary sets can be assembled (1 = yes) | 1 | at least 1 | yes |
| Highest tooth contact stress | 1,241 MPa | at most 1,500 MPa | yes |
| Highest tooth root stress | 344 MPa | at most 400 MPa | yes |
| Length of sets and clutches | 359 mm | at most 515 mm | yes |
| Case radius | 164 mm | at most 190 mm | yes |
| Motor, damper and separating clutch length | 222 mm | at most 240 mm | yes |
| Motor radius with its housing | 209 mm | at most 230 mm | yes |
| Motor airgap shear at peak torque | 36 kPa | at most 45 kPa | yes |
| Gearbox module mass (PTIS) | 192 kg | at most 195 kg | yes |
| Input speed at 196 mph in gear 6 | 6,524 rpm | at most 6,700 rpm | yes |
| 0 to 60 mph | 2.90 s | at most 3.10 s | yes |
| Steepest grade in reverse, on the motor alone | 48 % | at least 25 % | yes |

| gear | ratio | step to next | B1 | K1 | K2 | K3 | K4 | efficiency, teeth | highest clutch torque |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 4.114 | 1.37 | closed |  | closed |  | closed | 98.9 % | 5.18 x input |
| 2 | 3.000 | 1.30 | closed |  |  | closed | closed | 99.2 % | 3.00 x input |
| 3 | 2.300 | 1.47 |  |  | closed | closed | closed | 99.1 % | 3.00 x input |
| 4 | 1.567 | 1.25 | closed | closed |  |  | closed | 98.2 % | 1.86 x input |
| 5 | 1.254 | 1.25 |  | closed | closed |  | closed | 98.9 % | 2.09 x input |
| 6 | 1.000 | 1.26 |  | closed |  | closed | closed | 100.0 % | 2.59 x input |
| 7 | 0.796 | 1.16 |  | closed | closed | closed |  | 98.9 % | 3.00 x input |
| 8 | 0.686 |  | closed | closed |  | closed |  | 98.3 % | 3.00 x input |

| element | joins | highest torque | friction faces | length |
|---|---|---|---|---|
| B1 | R to case (brake) | 5,443 Nm | 8 | 40 mm |
| K1 | C1 to C2 | 3,150 Nm | 6 | 36 mm |
| K2 | R to C3 | 3,343 Nm | 6 | 36 mm |
| K3 | S to R4 | 1,389 Nm | 2 | 28 mm |
| K4 | C2 to R4 | 3,150 Nm | 6 | 36 mm |

| result | value |
|---|---|
| Shifts that change two elements at once | 3 to 4 |

<!-- end of results -->

## Notes

* **No reverse gear.** The motor drives the car backward in first. The car
  must always keep some battery charge for that.
* **The 3 to 4 shift changes two elements at once,** which is hard to do
  smoothly. The motor can cover the torque gap.
* **0 to 60 mph** assumes ideal launch control, 1.1 of tire grip and
  no-pause shifts, so a real car will be slower.
* **Mass** (192 kg) is a list of estimates.
* **Not done:** shaft and drum layout, bearings, ISO 6336 gear ratings,
  clutch heat, hydraulics, the center coupling, noise and control software.
