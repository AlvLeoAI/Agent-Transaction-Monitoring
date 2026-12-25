MERGE
Targeted audit of PR #25 (`origin/main...phase-2.1-exp3-setup`, merge-base `2e7acdf`, commits `1ca3ca8..e56efaf`, 11 commits; local `main` was not fast-forwarded past `545fbdf`, so `origin/main` at `2e7acdf` is the PR base). Offline validation passed cleanly on `e56efaf`: `uv run pytest -q` (1050 passed, 1 skipped), `uv run mypy` (52 source files, 0 issues), `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check`, and `gitleaks git --redact --verbose .` (66 commits, 0 leaks).
No findings.
Claims verified
1. Timeline and pre-registration immutability

* Commit order and DAG ancestry: `dab2a0c00828c80262ae017ee7b376d7f915495c` (`docs(eval): pre-register Experiment 3`, author and committer date `2026-12-25T12:53:44-03:00` / `15:53:44Z`) is an ancestor of `88dc2d68852e4591910bdd957c6dcbadbb95e7d8` (`2026-12-25T12:56:12-03:00` / `15:56:12Z`, the commit that added `system_v4.md`). Verified via `git cat-file -e` that `system_v4.md` did not exist at `dab2a0c`.
* Pre-call timestamps and citation: `evals/analysis/experiment_3.py` was committed in `84d735b5` (`16:27:48Z`). Both runs started at `16:31:05Z` (+37m 22s after `dab2a0c`):
   * 20261225T163105Z-v2-dev: earliest JSONL `created_at` `2026-12-25T16:31:05.950708+00:00`, latest `16:43:52.520811+00:00` (0 non-monotonic transitions).
   * 20261225T163105Z-v4-dev: earliest JSONL `created_at` `2026-12-25T16:31:05.914717+00:00`, latest `16:45:57.068896+00:00` (0 non-monotonic transitions).
   * Both `config.json` files and both `report.md` headers cite `experiment: "3"`, `commit: "dab2a0c00828c80262ae017ee7b376d7f915495c"`, `committed_at: "2026-12-25T12:53:44-03:00"`. Results were recorded in `f2dfb91` (`16:50:08Z`) and post-hoc observations in `0d95a4f` (`19:58:50Z`).
   * Scope note: Because this audit runs strictly offline (no network calls), GitHub's remote server push timestamp for `dab2a0c` cannot be verified locally; local git DAG, commit timestamps, `system_v4.md`'s absence in `dab2a0c`, and the pre-call `config.json` citation of `dab2a0c` are verified.
* Hypotheses text unchanged since `dab2a0c`: `git diff dab2a0c..e56efaf -- docs/eval/experiment-hypotheses.md` confirms zero changes before `## Experiment 3:` and only a single line changed before `### Results` (line 228 `- **Status:**`). Configuration, Definitions under test, Domain decision behind `velocity`, Counting rule, Hypotheses H3.1–H3.5, and Declared notes are byte-identical to `dab2a0c`.

2. `v4` equals `v2` plus the six registered definitions, byte for byte

* Diffed system_v2.md and system_v4.md directly against the six bullets extracted from `git show dab2a0c:docs/eval/experiment-hypotheses.md`: both prompts have 47 lines plus trailing `\n`, only lines 28–33 differ, and those six lines match `dab2a0c`'s `### Definitions under test` byte for byte. Proved by `test_v4_is_v2_with_the_pre_registered_typology_definitions_and_nothing_else` in test_prompts.py.
* `sha256(system_v4.md) == 9d1fef44a741647a609ae5677950ef8b79e3dde5c9f726f541a39063e76ac064` matches manifest.json, `config.json`, `report.md`, and 360/360 JSONL records of `20261225T163105Z-v4-dev`.
* `USER_MESSAGE_BUILDERS["v4"] is USER_MESSAGE_BUILDERS["v2"]` (assessment.py), proved by `test_v4_sends_the_v2_message_with_its_context` in test_user_message_v2.py. Recorded `user_message_sha256` matches across 360/360 calls of `v4`, new `v2`, Experiment 1 `v2`, and freshly built `build_user_message_v2` messages.

3. Every H3 bar, control check, and verdict (recomputed directly from raw JSONL without `evals/analysis`)

* Run integrity: Exact `{1, 2, 3} × 120 dev` coverage on both runs; 720 unique non-null `request_id`s across new `v2` + `v4` with 0 overlap with Experiment 1; 360/360 `claude-haiku-5-5`, effort `low`, `max_tokens=2048`; `uv.lock` versions (`anthropic 2.16.0`, `pydantic 2.14.4`, `pydantic-core 2.50.5`, `pydantic-settings 2.16.4`) match both `config.json` files; 0 cost-recomputation mismatches (`v2`: `184,642`, mean `512.9`, p95 `768`, cap `529,377`; `v4`: `214,106`, mean `594.7`, p95 `900`, cap `552,648`; total `398,748`); 0 `raw_output` re-parse mismatches on all 716 `valid` records; consistency `v2` `100/120` (`98/120` all-3-valid), `v4` `102/120` (`101/120` all-3-valid); all 4 `schema_invalid` records verified (`end_turn`, rationale lengths `655`, `611` under `v2` and `645`, `628` under `v4`).
* Evaluability: All 15 seeds have `>= 22` valid outputs under both versions (`S09` `v2` `22/24`, `S09` `v4` `23/24`, `S10` `v4` `23/24`, all others `24/24`).
* Control check (all 17 reference rows): Verified independently against `20261208T175144Z-v2-dev` and `20261225T163105Z-v2-dev`; largest differences are `S09` `structuring` (`+5`: `17/22` vs `12/23`), `S02-T` FP (`-4`: `14/24` vs `18/24`), and `S05-T` FP (`+3`: `24/24` vs `21/24`), none exceeding `6`.
* All 23 bars and 5 verdicts (experiment-hypotheses.md):
   * H3.1 — supported: `S06` `misdirection` `0/24` (`<= 3`), omits `other` `0/24` (`<= 4`), refutation (`>= 10`) not met; all 24 `v4` outputs name `other` only (`12` `high`, `12` `medium`).
   * H3.2 — supported: `S05` `layering` `18/24` (`2*18 >= 24`, missing on `.dev.00` and `.dev.02` runs 1–3), `S10` `layering` `20/23` (`2*20 >= 23`, missing on `.dev.04` runs 1–2 and `.dev.07` run 1), neither `<= 2`; `v4` also names `layering` on 2 `S09` outputs and nowhere else (`new v2`: `0/358`).
   * H3.3 — supported: `S02-T` FP `0/24` (`<= 6`), `S05-T` FP `6/24` (`<= 6`, `.dev.03` and `.dev.07` runs 1–3, all `medium` + `velocity`, 0 `layering`), neither `>= 15`.
   * H3.4 — refuted: `S09` `structuring` `11/23` (`>= 9` refutation bar met; `.dev.00`/`.dev.03`/`.dev.06` runs 1–3 and `.dev.01` runs 1 & 3); `velocity` present `23/23`.
   * H3.5 — refuted: 2 of 5 guards missed (`S04` risk not `high` `11/24 > 2`: `.dev.01`/`.dev.06`/`.dev.07` runs 1–3 and `.dev.00`/`.dev.05` run 2; `S03-T` FP `6/24 > 2`: `.dev.05`/`.dev.07` runs 1–3, all `medium` + `structuring`); other 3 guards met (0 required-typology misses across all 6 seeds, `S08` inflation `0/24`, invalid outputs `2/360 <= 6`). `v4` is recorded as not adopted (CLAUDE.md).
* Declared notes and other observations (experiment-hypotheses.md): Every cell of the Declared notes table (`S03` `high` `13/24`, `S06` `high` `12/24`, `S01-T` FP `14/24` and `structuring` `2/24`), the Negative controls table (`v4` `26/144` vs new `v2` `66/144`), memo recall/precision (`72/72`; `72/79` `v2`, `72/77` `v4`, all false flags on `S03-T`), and all 15 rows of the "Answers per seed" table matches raw JSONL counts exactly.

4. Post-hoc observations: figures, limits, and separation

* Separation and limits: Placed in its own `#### Post-hoc observations (not pre-registered)` subsection (experiment-hypotheses.md) with explicit callouts that nothing is a hypothesis or alters a verdict, and with every specific limitation stated (pattern-match share extraction with 1 percentage-point tolerance, thinking as an unrecorded heuristic confounded with variant, `S03`/`S04`/`S06` risk declared out of scope, `S04` 4 variants/memo and memo/amount confound). Threat T10 in threat-model.md accurately flags the Experiment 3 `S04` observation as not pre-registered, not audited, and not proving memo causation.
* Independent recomputation from raw JSONL + generators (without `evals/analysis`):
   * `S09` under `v4` (11 rows): Verified all 11 payment counts (`33, 32, 28, 37`), actual payment-share ranges (`7.0%..10.0%`, `6.4%..9.8%`, `7.2%..10.0%`), and read all 11 rationales verbatim: 8 genuinely state ~`7%`–`10%` of the 500 per-tx limit while still outputting `structuring`, and 3 genuinely miscompute (`"80-100%"` on `.dev.01` run 1, `"6% to 97%"` on `.dev.01` run 3, `"70-100%"` on `.dev.06` run 3).
   * `S03-T` under `v4` (6 rows): All 6 FPs (`.dev.05` and `.dev.07` runs 1–3, all `medium` + `structuring`) have `1` payment, as do all `8/8` `S03-T` dev variants.
   * Thinking estimate: Every cell of the 16-row table matches (`v2`: `32/79` thinking, `163/279` no thinking; `v4`: `115/134` thinking, `153/224` no thinking), per-variant splits match (`v2`: `22 / 88 / 10`; `v4`: `40 / 71 / 9`), and the reported gaps (`v2` `1.47` / `2.50`; `v4` `1.52` / `2.46`) match `_hundredths` integer floor-to-hundredths (`len(raw_output) * 100 // output_tokens`, exact values `1.4731`/`2.5000` and `1.5238`/`2.4658`).
   * `S03`, `S04`, `S06` rated `high`: Verified `20/24`, `24/24`, `18/24` (`62/72`) under `v2` and `13/24`, `13/24`, `12/24` (`38/72`) under `v4`.
   * `S04` by memo and amount share: Verified all 8 variants in ascending share order (`16.2%` to `59.5%`), per-memo counts (`wallet-migration-1`: `0/12` vs `4/12`; `wallet-migration-2`: `0/12` vs `7/12`), and lower/upper half counts (`0/12` vs `10/12`; `0/12` vs `1/12`).

5. Runner, report, and script changes; backwards compatibility

* records.py, run.py, and report.py add optional `dependencies: DependencyVersions | None = None`, record installed package metadata in new runs, and omit dependency rows from the report header when `dependencies is None`. Proved by test_eval_runner.py.
* Verified directly that all 5 committed run directories load cleanly via `RunSummary.model_validate_json` and rebuild byte-identically via `report_for_directory`:
   * `20261208T175142Z-v1-dev` (Exp 1 `v1`, `experiment=None`, `dependencies=None`) — byte-identical.
   * `20261208T175144Z-v2-dev` (Exp 1 `v2`, `experiment=None`, `dependencies=None`) — byte-identical.
   * `20261210T135815Z-v3-dev` (Exp 2 `v3`, `experiment="2"`, `dependencies=None`) — byte-identical.
   * `20261225T163105Z-v2-dev` (Exp 3 `v2`, `experiment="3"`, `dependencies` populated) — byte-identical.
   * `20261225T163105Z-v4-dev` (Exp 3 `v4`, `experiment="3"`, `dependencies` populated) — byte-identical.
* experiment_3.py and experiment_3_posthoc.py run strictly offline with integer arithmetic, validate `HELD_CONSTANT` and `DATASET_SHA256`, are discovered by `isolation_scan.modules("evals")` under `test_evals_never_refer_to_decisions`, and are covered by test_experiment_3_analysis.py and test_experiment_3_posthoc.py.
