# Head alloy samples: the first physical test

Stage T0 of the [test plan](cylinder.md#the-test-engine). The V8's cylinder head
is to be printed in an aluminum alloy with no published strength at the head's
temperature ([why this alloy](piston-and-head.md#the-heads-alloy)). These tests
settle whether it is strong enough before anybody makes a head.

Status: ready to send for quotes. The drawings are marked for review: the lab or
a qualified engineer should check them before metal is cut.

**Send this file: [request, test list and five drawings (PDF)](../hardware/head_alloy_samples/out/head_alloy_sample_drawings.pdf).**

Also there: [test list](../hardware/head_alloy_samples/out/test_list.csv),
[3D models](../hardware/head_alloy_samples/out/),
[data](../hardware/head_alloy_samples/samples.toml).

## Who can do it

You need two things, from one supplier or two: a printing service that runs the
alloy on a laser powder bed machine, and a materials lab that is accredited
(ISO/IEC 17025) for hot tensile and fatigue tests. Ask the powder's maker for a
printing service that already has settings for it.

## What is tested, and why

| set | samples | question |
|---|---|---|
| A | 28 tensile | Does it stay strong at 175 and 250 °C after 500 hours of heat, in both print directions? |
| B | 19 fatigue | Does it survive 100 million gas pulses? |
| C | 4 strain cycling | Does the metal between the valves survive heating and cooling, engine start after engine start? |
| D | 6 discs, 4 rods | Does it carry heat away as fast as the analysis assumes? |
| E | 2 passage blocks | Can 3.5 mm passages be printed, emptied of powder and held under pressure? |

Test the reserve alloy at the same time if you can. A failure then costs no
extra wait.

The 500 hours of heat take three weeks. Set B2 takes about 12 days a sample at
100 cycles a second.

## Pass or fail

Put the lab's numbers in a file as `evaluate.py` describes and run:

    python3 hardware/head_alloy_samples/evaluate.py results.csv

It says pass or fail for each set. Yield is judged by what at least 90 % of the
metal exceeds, with 95 % confidence, and not by the average. So scattered
results fail even when their average passes.

| result | then |
|---|---|
| all pass | the head can be detailed and a first one printed for the test engine |
| A, B or C fails | don't print a head; judge the reserve alloy's results |
| only D fails | put the measured conduction in `fea.toml` and run the head's analysis again |
| E fails | change the print position or the passages, then repeat E |
| both alloys fail | the engine's output comes down |

## Limits

* Sets A and B use smooth, machined samples. The passages keep their rough
  printed skin, which is weaker in fatigue. Set E tests that only under steady
  pressure. The test engine and later rig tests must cover the rest.
* 500 hours is not the head's whole life. Longer exposure follows if the alloy
  passes.
* The strain range and cycle count in set C are this project's estimate.
