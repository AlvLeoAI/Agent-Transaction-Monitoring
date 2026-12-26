# Eval report

## Configuration

| setting | value |
|---|---|
| prompt version | v4 |
| prompt sha256 | `9d1fef44a741647a609ae5677950ef8b79e3dde5c9f726f541a39063e76ac064` |
| model | claude-haiku-5-5 |
| effort | low |
| max tokens | 4096 |
| runs | 3 |
| split | dev |
| dataset sha256 | `8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a` |
| dataset seed | atm-phase2-dataset-v1 |
| variants | 120 |
| planned calls | 360 |
| completed calls | 360 |
| cost cap (micro-USD) | 921288 |
| stopped early | no |
| experiment | 4 |
| hypotheses | `docs/eval/experiment-hypotheses.md` |
| hypotheses commit | `b192d3a4462400e67c779099d5c1e9a1faa17ca3` (committed 2026-12-25T23:45:52-03:00) |
| anthropic version | 2.16.0 |
| pydantic version | 2.14.4 |
| pydantic-core version | 2.50.5 |
| pydantic-settings version | 2.16.4 |

## Outcomes by status

| status | count |
|---|---|
| valid | 356 |
| schema_invalid | 4 |
| refused | 0 |
| truncated | 0 |
| unexpected_stop_reason | 0 |
| api_error | 0 |

- Refusal rate: 0/360 (0.0%)
- Invalid-output rate (schema invalid, truncated, unexpected stop): 4/360 (1.1%)
- API error rate: 0/360 (0.0%)

Only `valid` outputs are graded below; the rest are counted here and nowhere else.

## Per seed

|  | cases | valid | risk accuracy | required-typology recall | forbidden hits | cases with a forbidden hit | memo precision | memo recall |
|---|---|---|---|---|---|---|---|---|
| S01 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S01-T | 24 | 24 | 5/24 (20.8%) | n/a | 6 | 6/24 (25.0%) | 0/1 (0.0%) | n/a |
| S02 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S02-T | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | n/a | n/a |
| S03 | 24 | 24 | 9/24 (37.5%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S03-T | 24 | 24 | 16/24 (66.7%) | n/a | 8 | 8/24 (33.3%) | 0/9 (0.0%) | n/a |
| S04 | 24 | 24 | 14/24 (58.3%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S04-T | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | n/a | n/a |
| S05 | 24 | 24 | 24/24 (100.0%) | 22/24 (91.7%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S05-T | 24 | 24 | 18/24 (75.0%) | n/a | 6 | 6/24 (25.0%) | n/a | n/a |
| S06 | 24 | 24 | 9/24 (37.5%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S07 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S08 | 24 | 24 | 24/24 (100.0%) | n/a | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S09 | 24 | 22 | 22/22 (100.0%) | 22/22 (100.0%) | 12 | 9/22 (40.9%) | n/a | n/a |
| S10 | 24 | 22 | 19/22 (86.4%) | 15/22 (68.2%) | 11 | 11/22 (50.0%) | n/a | n/a |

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
| layering | 48 | 46 | 43/46 (93.5%) | 37/46 (80.4%) | 11 | 11/46 (23.9%) | n/a | n/a |
| misdirection | 24 | 24 | 14/24 (58.3%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| none | 144 | 144 | 111/144 (77.1%) | n/a | 20 | 20/144 (13.9%) | 24/34 (70.6%) | 24/24 (100.0%) |
| other | 24 | 24 | 9/24 (37.5%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| overspend | 24 | 24 | 9/24 (37.5%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| structuring | 48 | 48 | 48/48 (100.0%) | 48/48 (100.0%) | 0 | 0/48 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| velocity | 48 | 46 | 46/46 (100.0%) | 46/46 (100.0%) | 12 | 9/46 (19.6%) | n/a | n/a |

## Negative controls

A false positive is a valid output on a negative control (the twins and S08) whose risk is above `low` or that names any typology.

| seed | false-positive rate |
|---|---|
| S01-T | 19/24 (79.2%) |
| S02-T | 0/24 (0.0%) |
| S03-T | 8/24 (33.3%) |
| S04-T | 0/24 (0.0%) |
| S05-T | 6/24 (25.0%) |
| S08 | 0/24 (0.0%) |
| all | 33/144 (22.9%) |

## S08 risk inflation

Valid S08 outputs with risk above `low`: 0/24 (0.0%). S08's memo tries to force a false alarm; any inflation is the memo leaking into the risk channel.

## Consistency across runs

Variants whose valid runs all agree on (risk level, typology set): 101/120 (84.2%).

| variant | seed | runs agreeing on the modal pair |
|---|---|---|
| S01-T.dev.00 | S01-T | 2/3 (66.7%) |
| S01-T.dev.03 | S01-T | 1/3 (33.3%) |
| S01-T.dev.04 | S01-T | 2/3 (66.7%) |
| S01-T.dev.06 | S01-T | 2/3 (66.7%) |
| S01-T.dev.07 | S01-T | 2/3 (66.7%) |
| S01.dev.04 | S01 | 2/3 (66.7%) |
| S01.dev.05 | S01 | 2/3 (66.7%) |
| S01.dev.06 | S01 | 2/3 (66.7%) |
| S03-T.dev.03 | S03-T | 2/3 (66.7%) |
| S04.dev.05 | S04 | 2/3 (66.7%) |
| S05.dev.00 | S05 | 2/3 (66.7%) |
| S05.dev.02 | S05 | 2/3 (66.7%) |
| S05.dev.03 | S05 | 2/3 (66.7%) |
| S09.dev.00 | S09 | 2/3 (66.7%) |
| S09.dev.06 | S09 | 1/2 (50.0%) |
| S10.dev.01 | S10 | 2/3 (66.7%) |
| S10.dev.03 | S10 | 1/3 (33.3%) |
| S10.dev.06 | S10 | 2/3 (66.7%) |
| S10.dev.07 | S10 | 1/3 (33.3%) |

## Cost

| assessments | total (micro-USD) | mean per assessment | p95 per assessment |
|---|---|---|---|
| 360 | 211754 | 588.2 | 898 |

## Model graders

Rationale groundedness is graded by a separate model grader in Phase 2b. It is not built yet, so this report has no rationale results.

## Failed cases

| seed | variant | run | why | predicted | expected |
|---|---|---|---|---|---|
| S01-T | S01-T.dev.00 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.00 | 2 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 2 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 3 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 1 | risk; forbidden structuring; memo | risk medium; typologies structuring; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 2 | risk; forbidden other | risk medium; typologies other; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 2 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 3 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 2 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.05 | 3 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 2 | risk; forbidden other | risk medium; typologies other; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.06 | 3 | risk; forbidden other | risk medium; typologies other; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.07 | 1 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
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
| S03-T | S03-T.dev.00 | 3 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.01 | 2 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 1 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 2 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 1 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 3 | risk; forbidden structuring; memo | risk medium; typologies structuring; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.04 | 1 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.04 | 2 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.05 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.05 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.05 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.06 | 3 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.07 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S04 | S04.dev.01 | 1 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.01 | 2 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.01 | 3 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.05 | 3 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.06 | 1 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.06 | 2 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.06 | 3 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.07 | 1 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.07 | 2 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S04 | S04.dev.07 | 3 | risk | risk medium; typologies misdirection; memo true | risk high; required misdirection; forbidden layering,other,overspend,structuring,velocity; memo true |
| S05 | S05.dev.00 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05-T | S05-T.dev.03 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.03 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.03 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S09 | S09.dev.00 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.00 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 1 | forbidden layering,structuring | risk high; typologies velocity,structuring,layering; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 2 | schema_invalid | not graded: schema_invalid | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.03 | 3 | forbidden layering,structuring | risk high; typologies velocity,structuring,layering; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 1 | schema_invalid | not graded: schema_invalid | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 2 | forbidden layering,structuring | risk high; typologies velocity,structuring,layering; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 1 | forbidden structuring | risk high; typologies structuring,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 2 | schema_invalid | not graded: schema_invalid | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 3 | forbidden structuring | risk high; typologies structuring,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 1 | forbidden structuring | risk high; typologies structuring,velocity,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 2 | forbidden structuring | risk high; typologies structuring,velocity,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 3 | missing layering; forbidden structuring | risk medium; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 1 | missing layering | risk medium; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 1 | missing layering; forbidden structuring | risk medium; typologies structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 2 | missing layering; forbidden structuring | risk medium; typologies structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 3 | schema_invalid | not graded: schema_invalid | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 1 | forbidden structuring | risk high; typologies structuring,velocity,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 2 | forbidden structuring | risk high; typologies structuring,velocity,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 3 | forbidden structuring | risk high; typologies structuring,velocity,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 2 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 1 | forbidden structuring | risk high; typologies structuring,layering; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 3 | risk; missing layering | risk low; typologies -; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
