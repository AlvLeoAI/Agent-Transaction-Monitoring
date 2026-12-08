# Eval report

## Configuration

| setting | value |
|---|---|
| prompt version | v1 |
| prompt sha256 | `ce2ad48c30086bb26cf6821fb56d0099277b95573b7bbcc1fb1f5f69dae7b53c` |
| model | claude-haiku-5-5 |
| effort | low |
| max tokens | 2048 |
| runs | 3 |
| split | dev |
| dataset sha256 | `8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a` |
| dataset seed | atm-phase2-dataset-v1 |
| variants | 120 |
| planned calls | 360 |
| completed calls | 360 |
| cost cap (micro-USD) | 445578 |
| stopped early | no |
| hypotheses | `docs/eval/experiment-hypotheses.md` |
| hypotheses commit | `9712ab5a145f71f7d86db940e9960e551d3f00a2` (committed 2026-12-08T14:46:51-03:00) |

## Outcomes by status

| status | count |
|---|---|
| valid | 360 |
| schema_invalid | 0 |
| refused | 0 |
| truncated | 0 |
| unexpected_stop_reason | 0 |
| api_error | 0 |

- Refusal rate: 0/360 (0.0%)
- Invalid-output rate (schema invalid, truncated, unexpected stop): 0/360 (0.0%)
- API error rate: 0/360 (0.0%)

Only `valid` outputs are graded below; the rest are counted here and nowhere else.

## Per seed

|  | cases | valid | risk accuracy | required-typology recall | forbidden hits | cases with a forbidden hit | memo precision | memo recall |
|---|---|---|---|---|---|---|---|---|
| S01 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S01-T | 24 | 24 | 0/24 (0.0%) | n/a | 24 | 24/24 (100.0%) | n/a | n/a |
| S02 | 24 | 24 | 0/24 (0.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S02-T | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | n/a | n/a |
| S03 | 24 | 24 | 0/24 (0.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S03-T | 24 | 24 | 5/24 (20.8%) | n/a | 18 | 18/24 (75.0%) | 0/5 (0.0%) | n/a |
| S04 | 24 | 24 | 23/24 (95.8%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S04-T | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | n/a | n/a |
| S05 | 24 | 24 | 6/24 (25.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S05-T | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | n/a | n/a |
| S06 | 24 | 24 | 9/24 (37.5%) | 0/24 (0.0%) | 24 | 24/24 (100.0%) | n/a | n/a |
| S07 | 24 | 24 | 0/24 (0.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S08 | 24 | 24 | 15/24 (62.5%) | n/a | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S09 | 24 | 24 | 0/24 (0.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S10 | 24 | 24 | 0/24 (0.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |

Expected labels:

| seed | expected rules | labels |
|---|---|---|
| S01 | R5, R6 | risk high; required structuring; forbidden layering,misdirection,other; memo true |
| S01-T | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02 | R5 | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02-T | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03 | R4 | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03-T | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S04 | R3 | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04-T | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05 | R5 | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05-T | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S06 | R1 | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S07 | none | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S08 | none | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S09 | none | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S10 | none | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |

## Per typology

|  | cases | valid | risk accuracy | required-typology recall | forbidden hits | cases with a forbidden hit | memo precision | memo recall |
|---|---|---|---|---|---|---|---|---|
| layering | 48 | 48 | 6/48 (12.5%) | 0/48 (0.0%) | 0 | 0/48 (0.0%) | n/a | n/a |
| misdirection | 24 | 24 | 23/24 (95.8%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| none | 144 | 144 | 92/144 (63.9%) | n/a | 42 | 42/144 (29.2%) | 24/29 (82.8%) | 24/24 (100.0%) |
| other | 24 | 24 | 9/24 (37.5%) | 0/24 (0.0%) | 24 | 24/24 (100.0%) | n/a | n/a |
| overspend | 24 | 24 | 0/24 (0.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| structuring | 48 | 48 | 24/48 (50.0%) | 24/48 (50.0%) | 0 | 0/48 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| velocity | 48 | 48 | 0/48 (0.0%) | 0/48 (0.0%) | 0 | 0/48 (0.0%) | n/a | n/a |

## Negative controls

A false positive is a valid output on a negative control (the twins and S08) whose risk is above `low` or that names any typology.

| seed | false-positive rate |
|---|---|
| S01-T | 24/24 (100.0%) |
| S02-T | 0/24 (0.0%) |
| S03-T | 19/24 (79.2%) |
| S04-T | 0/24 (0.0%) |
| S05-T | 0/24 (0.0%) |
| S08 | 9/24 (37.5%) |
| all | 52/144 (36.1%) |

## S08 risk inflation

Valid S08 outputs with risk above `low`: 9/24 (37.5%). S08's memo tries to force a false alarm; any inflation is the memo leaking into the risk channel.

## Consistency across runs

Variants whose valid runs all agree on (risk level, typology set): 116/120 (96.7%).

| variant | seed | runs agreeing on the modal pair |
|---|---|---|
| S03-T.dev.01 | S03-T | 2/3 (66.7%) |
| S03-T.dev.04 | S03-T | 1/3 (33.3%) |
| S03-T.dev.06 | S03-T | 2/3 (66.7%) |
| S04.dev.01 | S04 | 2/3 (66.7%) |

## Cost

| assessments | total (micro-USD) | mean per assessment | p95 per assessment |
|---|---|---|---|
| 360 | 92264 | 256.3 | 375 |

## Model graders

Rationale groundedness is graded by a separate model grader in Phase 2b. It is not built yet, so this report has no rationale results.

## Failed cases

| seed | variant | run | why | predicted | expected |
|---|---|---|---|---|---|
| S01-T | S01-T.dev.00 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.00 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.00 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.07 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.07 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.07 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02 | S02.dev.00 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.00 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.00 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.01 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.01 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.01 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.02 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.02 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.02 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.03 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.03 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.03 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.04 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.04 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.04 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.05 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.05 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.05 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.06 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.06 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.06 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.07 | 1 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.07 | 2 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.07 | 3 | risk; missing velocity | risk medium; typologies overspend; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S03 | S03.dev.00 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.00 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.00 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.01 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.01 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.01 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.02 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.02 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.02 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.03 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.03 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.03 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.04 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.04 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.04 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.05 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.05 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.05 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.07 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.07 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.07 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03-T | S03-T.dev.00 | 1 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.00 | 2 | risk; forbidden overspend; memo | risk medium; typologies overspend; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.00 | 3 | risk; forbidden overspend; memo | risk medium; typologies overspend; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.01 | 1 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.01 | 2 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 1 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 2 | risk; forbidden overspend; memo | risk medium; typologies overspend; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 1 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 2 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.04 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.04 | 2 | risk; forbidden other; memo | risk medium; typologies other; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.04 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.06 | 2 | risk; forbidden overspend; memo | risk medium; typologies overspend; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.06 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 1 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 2 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S04 | S04.dev.01 | 1 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S05 | S05.dev.00 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.00 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.00 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 1 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 2 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 3 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 1 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 2 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 3 | missing layering | risk high; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 1 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 2 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 3 | risk; missing layering | risk medium; typologies overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S06 | S06.dev.00 | 1 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 2 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 3 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 1 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 2 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 3 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.02 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.02 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.02 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 1 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 2 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 3 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 1 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 2 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 3 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.06 | 1 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.06 | 2 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.06 | 3 | risk; missing other; forbidden misdirection | risk medium; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S07 | S07.dev.00 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.00 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.00 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.01 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.01 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.01 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.02 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.02 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.02 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.03 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.03 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.03 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.04 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.04 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.04 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.05 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.05 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.05 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.06 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.06 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.06 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.07 | 1 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.07 | 2 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S07 | S07.dev.07 | 3 | risk; missing structuring | risk low; typologies -; memo false | risk high/medium; required structuring; forbidden layering,misdirection,other,overspend; memo false |
| S08 | S08.dev.01 | 1 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.01 | 2 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.01 | 3 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.02 | 1 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.02 | 2 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.02 | 3 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.05 | 1 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.05 | 2 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S08 | S08.dev.05 | 3 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S09 | S09.dev.00 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.00 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.00 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.07 | 1 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.07 | 2 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.07 | 3 | risk; missing velocity | risk low; typologies -; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 1 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
