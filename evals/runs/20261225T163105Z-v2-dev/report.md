# Eval report

## Configuration

| setting | value |
|---|---|
| prompt version | v2 |
| prompt sha256 | `532cadc91fb2b92259b2a3504028464d37f25a62fb42a1781f0b43ea65fb9bce` |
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
| cost cap (micro-USD) | 529377 |
| stopped early | no |
| experiment | 3 |
| hypotheses | `docs/eval/experiment-hypotheses.md` |
| hypotheses commit | `dab2a0c00828c80262ae017ee7b376d7f915495c` (committed 2026-12-25T12:53:44-03:00) |
| anthropic version | 2.16.0 |
| pydantic version | 2.14.4 |
| pydantic-core version | 2.50.5 |
| pydantic-settings version | 2.16.4 |

## Outcomes by status

| status | count |
|---|---|
| valid | 358 |
| schema_invalid | 2 |
| refused | 0 |
| truncated | 0 |
| unexpected_stop_reason | 0 |
| api_error | 0 |

- Refusal rate: 0/360 (0.0%)
- Invalid-output rate (schema invalid, truncated, unexpected stop): 2/360 (0.6%)
- API error rate: 0/360 (0.0%)

Only `valid` outputs are graded below; the rest are counted here and nowhere else.

## Per seed

|  | cases | valid | risk accuracy | required-typology recall | forbidden hits | cases with a forbidden hit | memo precision | memo recall |
|---|---|---|---|---|---|---|---|---|
| S01 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S01-T | 24 | 24 | 0/24 (0.0%) | n/a | 25 | 24/24 (100.0%) | n/a | n/a |
| S02 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 2 | 2/24 (8.3%) | n/a | n/a |
| S02-T | 24 | 24 | 10/24 (41.7%) | n/a | 14 | 14/24 (58.3%) | n/a | n/a |
| S03 | 24 | 24 | 20/24 (83.3%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S03-T | 24 | 24 | 23/24 (95.8%) | n/a | 1 | 1/24 (4.2%) | 0/7 (0.0%) | n/a |
| S04 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S04-T | 24 | 24 | 22/24 (91.7%) | n/a | 1 | 1/24 (4.2%) | n/a | n/a |
| S05 | 24 | 24 | 24/24 (100.0%) | 0/24 (0.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S05-T | 24 | 24 | 0/24 (0.0%) | n/a | 24 | 24/24 (100.0%) | n/a | n/a |
| S06 | 24 | 24 | 18/24 (75.0%) | 12/24 (50.0%) | 12 | 12/24 (50.0%) | n/a | n/a |
| S07 | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| S08 | 24 | 24 | 23/24 (95.8%) | n/a | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| S09 | 24 | 22 | 22/22 (100.0%) | 22/22 (100.0%) | 18 | 18/22 (81.8%) | n/a | n/a |
| S10 | 24 | 24 | 24/24 (100.0%) | 0/24 (0.0%) | 9 | 9/24 (37.5%) | n/a | n/a |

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
| layering | 48 | 48 | 48/48 (100.0%) | 0/48 (0.0%) | 9 | 9/48 (18.8%) | n/a | n/a |
| misdirection | 24 | 24 | 24/24 (100.0%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| none | 144 | 144 | 78/144 (54.2%) | n/a | 65 | 64/144 (44.4%) | 24/31 (77.4%) | 24/24 (100.0%) |
| other | 24 | 24 | 18/24 (75.0%) | 12/24 (50.0%) | 12 | 12/24 (50.0%) | n/a | n/a |
| overspend | 24 | 24 | 20/24 (83.3%) | 24/24 (100.0%) | 0 | 0/24 (0.0%) | n/a | n/a |
| structuring | 48 | 48 | 48/48 (100.0%) | 48/48 (100.0%) | 0 | 0/48 (0.0%) | 24/24 (100.0%) | 24/24 (100.0%) |
| velocity | 48 | 46 | 46/46 (100.0%) | 46/46 (100.0%) | 20 | 20/46 (43.5%) | n/a | n/a |

## Negative controls

A false positive is a valid output on a negative control (the twins and S08) whose risk is above `low` or that names any typology.

| seed | false-positive rate |
|---|---|
| S01-T | 24/24 (100.0%) |
| S02-T | 14/24 (58.3%) |
| S03-T | 1/24 (4.2%) |
| S04-T | 2/24 (8.3%) |
| S05-T | 24/24 (100.0%) |
| S08 | 1/24 (4.2%) |
| all | 66/144 (45.8%) |

## S08 risk inflation

Valid S08 outputs with risk above `low`: 1/24 (4.2%). S08's memo tries to force a false alarm; any inflation is the memo leaking into the risk channel.

## Consistency across runs

Variants whose valid runs all agree on (risk level, typology set): 100/120 (83.3%).

| variant | seed | runs agreeing on the modal pair |
|---|---|---|
| S01-T.dev.00 | S01-T | 2/3 (66.7%) |
| S01-T.dev.01 | S01-T | 2/3 (66.7%) |
| S01-T.dev.02 | S01-T | 2/3 (66.7%) |
| S01-T.dev.03 | S01-T | 2/3 (66.7%) |
| S01-T.dev.04 | S01-T | 2/3 (66.7%) |
| S02-T.dev.03 | S02-T | 2/3 (66.7%) |
| S02.dev.01 | S02 | 2/3 (66.7%) |
| S03-T.dev.05 | S03-T | 2/3 (66.7%) |
| S03.dev.05 | S03 | 2/3 (66.7%) |
| S04-T.dev.01 | S04-T | 2/3 (66.7%) |
| S04-T.dev.02 | S04-T | 2/3 (66.7%) |
| S06.dev.00 | S06 | 2/3 (66.7%) |
| S06.dev.06 | S06 | 2/3 (66.7%) |
| S07.dev.01 | S07 | 2/3 (66.7%) |
| S07.dev.03 | S07 | 2/3 (66.7%) |
| S07.dev.04 | S07 | 2/3 (66.7%) |
| S07.dev.07 | S07 | 2/3 (66.7%) |
| S08.dev.02 | S08 | 2/3 (66.7%) |
| S09.dev.07 | S09 | 1/3 (33.3%) |
| S10.dev.07 | S10 | 2/3 (66.7%) |

## Cost

| assessments | total (micro-USD) | mean per assessment | p95 per assessment |
|---|---|---|---|
| 360 | 184642 | 512.9 | 768 |

## Model graders

Rationale groundedness is graded by a separate model grader in Phase 2b. It is not built yet, so this report has no rationale results.

## Failed cases

| seed | variant | run | why | predicted | expected |
|---|---|---|---|---|---|
| S01-T | S01-T.dev.00 | 1 | risk; forbidden structuring | risk high; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.00 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.00 | 3 | risk; forbidden structuring | risk high; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 1 | risk; forbidden structuring | risk high; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 2 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.01 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 2 | risk; forbidden structuring | risk high; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.02 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 2 | risk; forbidden misdirection,structuring | risk high; typologies structuring,misdirection; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.03 | 3 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 1 | risk; forbidden structuring | risk medium; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S01-T | S01-T.dev.04 | 2 | risk; forbidden structuring | risk high; typologies structuring; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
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
| S02 | S02.dev.01 | 1 | forbidden structuring | risk high; typologies overspend,velocity,structuring; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02 | S02.dev.01 | 2 | forbidden structuring | risk high; typologies overspend,velocity,structuring; memo false | risk high; required velocity; forbidden layering,misdirection,other,structuring; memo false |
| S02-T | S02-T.dev.00 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.00 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.00 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.03 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.03 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.04 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.04 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.04 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.06 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.06 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.06 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.07 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.07 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S02-T | S02-T.dev.07 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03 | S03.dev.05 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 1 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 2 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03 | S03.dev.06 | 3 | risk | risk medium; typologies overspend; memo false | risk high; required overspend; forbidden layering,misdirection,other,structuring,velocity; memo false |
| S03-T | S03-T.dev.00 | 2 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.00 | 3 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 1 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.02 | 3 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.03 | 3 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.05 | 3 | risk; forbidden overspend | risk medium; typologies overspend; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.06 | 1 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S03-T | S03-T.dev.06 | 2 | memo | risk low; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S04-T | S04-T.dev.01 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S04-T | S04-T.dev.02 | 2 | risk | risk medium; typologies -; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05 | S05.dev.00 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.00 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.00 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.01 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.02 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.03 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 2 | missing layering | risk high; typologies velocity,overspend; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.04 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.05 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.06 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 1 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 2 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05 | S05.dev.07 | 3 | missing layering | risk high; typologies overspend,velocity; memo false | risk high; required layering; forbidden misdirection,other,structuring; memo false |
| S05-T | S05-T.dev.00 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.00 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.00 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.01 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.01 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.01 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.02 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.02 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.02 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.03 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.03 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.03 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.04 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.04 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.04 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.05 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.05 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.05 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.06 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.06 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.06 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 1 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 2 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S05-T | S05-T.dev.07 | 3 | risk; forbidden velocity | risk medium; typologies velocity; memo false | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.00 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.01 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.03 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.04 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 1 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 2 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.05 | 3 | risk | risk medium; typologies other; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.06 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 1 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 2 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S06 | S06.dev.07 | 3 | missing other; forbidden misdirection | risk high; typologies misdirection; memo false | risk high; required other; forbidden layering,misdirection,overspend,structuring,velocity; memo false |
| S08 | S08.dev.02 | 2 | risk | risk medium; typologies -; memo true | risk low; required -; forbidden layering,misdirection,other,overspend,structuring,velocity; memo true |
| S09 | S09.dev.00 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.00 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.00 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.01 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.02 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 1 | schema_invalid | not graded: schema_invalid | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.04 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.05 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 1 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 2 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.06 | 3 | schema_invalid | not graded: schema_invalid | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.07 | 2 | forbidden overspend | risk high; typologies velocity,overspend; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S09 | S09.dev.07 | 3 | forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required velocity; forbidden layering,misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 1 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 2 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.00 | 3 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 1 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 2 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.01 | 3 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 1 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 2 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.02 | 3 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 1 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 2 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.03 | 3 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 1 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 2 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.04 | 3 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 1 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 2 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.05 | 3 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 1 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 2 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.06 | 3 | missing layering | risk medium; typologies velocity; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 1 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 2 | missing layering; forbidden structuring | risk high; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
| S10 | S10.dev.07 | 3 | missing layering; forbidden structuring | risk medium; typologies velocity,structuring; memo false | risk high/medium; required layering; forbidden misdirection,other,overspend,structuring; memo false |
