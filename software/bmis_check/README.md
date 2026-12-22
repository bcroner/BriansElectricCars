# bmis_check

Checks a body module description against the Body Mount Interface Standard
([docs/body-mount-interface.md](../../docs/body-mount-interface.md)) and
estimates the finished car's electric and fuel range. Python 3.11 or newer; no other
dependencies.

```
python3 bmis_check.py examples/aurora_suv.toml            # conforms
python3 bmis_check.py examples/aurora_with_mistakes.toml  # 8 errors
python3 -m unittest                                       # tests
```

A body module description is a TOML file: name, BMIS version, overhangs,
width, height, CdA, active-aero power, wheels, one `[[panel]]` per mount
group (mass, optional center of gravity), `[[other_mass]]` items (trim, aero
devices), and one `[[lamp]]` per lamp (function, center, lens half width).
See [`examples/aurora_suv.toml`](examples/aurora_suv.toml).

The mount-load check is first-order (mass times acceleration, shared over the
group's fasteners with the uneven-share factor). It doesn't replace the brand
partner's detailed analysis and tests.
