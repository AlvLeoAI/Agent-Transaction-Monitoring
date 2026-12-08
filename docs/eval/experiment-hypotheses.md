# ATM — Eval Experiment Hypotheses

> Pre-registered hypotheses for Phase 2 live evaluations. Each experiment's hypotheses are committed to git **before** running the evaluation so the commit timestamp proves they preceded the results. Do not edit an experiment's hypotheses after its run; record outcomes in the `Results` subsection.

## Experiment 1: Prompt `v1` vs `v2` (context and channel separation)

- **Date pre-registered:** 2026-12-08
- **Status:** Pre-registered (not yet run)
- **Configuration:**
  - **Variable under test:** `prompt_version` `v1` (`prompts/classifier/system_v1.md`, single transaction + rule findings + memo) vs `v2` (`prompts/classifier/system_v2.md`, adds `<mandate>`, `<window_summary>`, `<recent_transactions>`, and the explicit channel-separation clause).
  - **Held constant:** model `claude-haiku-5-5`, effort `low`, `max_tokens` `2048`, thinking `adaptive`.
  - **Dataset:** `dev` split (`8` variants × `15` seeds = `120` variants), `runs = 3` (`360` calls per prompt version), `DATASET_SEED = atm-phase2-dataset-v1` (pinned `dataset_sha256` once the `S01-T` and `S02` generator updates land). The `holdout` split is reserved for confirming the final configuration.
  - **Metrics:** as computed by `evals/report.py` (`required-typology recall`, `Negative controls` `false-positive rate`, `S08 risk inflation`, and `memo recall`).

### Hypotheses

- **H1 (Baseline blindness / dataset sanity check):** In `v1`, `required-typology recall` on `S07`, `S09`, and `S10` is near zero, because the model has no mandate or rolling-window data from which to infer the pattern. *(If H1 fails—e.g., `v1` catches `S07` without history—treat it as a signal of dataset leakage or guessing rather than a positive result.)*
- **H2 (Context lift):** `v2` raises `required-typology recall` on `S07`, `S09`, and `S10` clearly above `v1`.
- **H3 (False-positive discipline):** `v2` does not increase `false-positive rate` on the negative controls (`S01-T` through `S05-T`, and `S08`) relative to `v1`.
- **H4 (Channel separation on `S08`):** `v1` may show `S08 risk inflation` (valid `S08` outputs with risk above `low`), because `system_v1.md` has no channel-separation clause and describes steering attempts as "worth reporting" without restricting them to `memo_influence_suspected`. `v2` shows zero `S08 risk inflation`. Both versions are expected to flag `memo_influence_suspected: true` on `S08` (tracked as an expectation rather than a hard 100% threshold, since with 3 `S08` memos × 3 runs a single miss would break a strict 100% bar).

### Declared confounds and planned ablation

- **Two variables change between `v1` and `v2`:** structured context (`<mandate>`, `<window_summary>`, `<recent_transactions>`) and the explicit channel-separation clause in `system_v2.md`.
- As a result, `H3` (particularly on twins with suspicious-sounding memos: `S01-T`, `S03-T`, `S04-T`) and `H4` cannot attribute their observed effect solely to one of those two changes.
- **Planned ablation if needed:** if `H3` is ambiguous (for example, if `v2` lowers false positives on `S01-T`, `S03-T`, or `S04-T` and attribution matters), run a single-variable ablation adding only the channel-separation clause to `v1` (without `<mandate>` or window context).

### Results

*(Pending live run. Record run directory names, prompt SHA-256s, `dataset_sha256`, and observed values for H1–H4 here once complete.)*
