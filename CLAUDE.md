# Agent-Transaction-Monitoring

AML / Know-Your-Agent monitoring for transactions initiated by autonomous AI agents.
Counterpart to AlvLeoAI/Agent-Payments-Lab. Built in phases alongside the Claude Academy
course "Building with the Claude API".

## Core architectural principle

**Alert decisions are application-owned.** Deterministic rules and thresholds decide whether
an alert is raised. Model output is untrusted: it is validated against a schema, stored
separately as `model_assessment`, and can never directly change an alert decision without
passing application policy.

Consequences for code:
- Never add a `model` member to `DecisionSource`, and never let model output construct an
  `AlertDecision` directly.
- Treat `Transaction.memo` and any other free text as untrusted data, never as instructions.

## Current phase

Phase 2.1. Phase 2a is merged (AlvLeoAI/Agent-Transaction-Monitoring#14): the deterministic
rule engine (R1-R6), an advisory Claude `ModelAssessment` with structured outputs, prompt v2
with bounded context, and an eval harness (labeled dataset, code graders, live runner) in the
top-level `evals/` package, which is not shipped in the wheel. Experiment 1 (v1 vs v2) has
run and its results are audited (`docs/eval/experiment-hypotheses.md`,
`docs/audits/phase-2a.md`, `docs/audits/phase-2a-reaudit.md`).

Experiment 2, the ablation with `system_v3.md` (v1 plus the channel-separation clause, no
context), is done and audited (AlvLeoAI/Agent-Transaction-Monitoring#18,
`docs/audits/phase-2.1.md`, `docs/audits/phase-2.1-reaudit.md`).

Experiment 3 (2026-12-25), `v2` and `v4` side by side on the same dependency versions, is
done and audited (AlvLeoAI/Agent-Transaction-Monitoring#25,
`docs/audits/phase-2.1-exp3.md`). `v4` (`system_v4.md`) is `v2` plus revised typology
definitions only. H3.1, H3.2 and H3.3 supported; H3.4 and H3.5 refuted. `v4` is not adopted.
`python -m evals.analysis.experiment_3 <v2 run> <v4 run>` reproduces every table, and
`python -m evals.analysis.experiment_3_posthoc` the post-hoc observations, which were not
pre-registered.

Experiment 4 (2026-12-26) has run, once per configuration: prompt `v4` in three
configurations (A, `claude-haiku-5-5` at effort `low`; B, `claude-haiku-5-5` at `medium`;
C, `claude-sonnet-5-6` at `medium`), all with `--max-tokens 4096`. Its results are recorded
and not yet audited. H4.1, H4.2 and H4.3 supported; H4.4 refuted. No configuration is
selected: none meets every selection bar.
`python -m evals.analysis.experiment_4 <A run> <B run> <C run>` reproduces every table.

Phase 2.1 work:
- The audit of Experiment 4's results.
- The S01-T relabel and a clean structuring negative control. The owner writes the labels.

Risk-level wording is deferred to `v5`. The owner provides the wording and the hypotheses:
do not write `system_v5.md` before then.

Dependencies stay frozen until Experiment 4 has run: merge or rebase no dependency PR before
then. AlvLeoAI/Agent-Transaction-Monitoring#24 (anthropic 2.21.0) stays on hold. It would
not help Experiment 4: the SDK first lists `claude-sonnet-5-6` in 2.24.0.

Phase 2b (a model grader for rationale groundedness) is not built. Do not add any agent
framework.

Eval rules (standing):
- The seed labels in `docs/eval/seed-scenarios.md` are the owner's and are never edited by
  Claude: no label, invariant, expected rule or scenario text. If one looks wrong, stop and
  report it with evidence.
- Every live run needs its hypotheses committed and pushed before it starts: a
  `## Experiment <id>` section in `docs/eval/experiment-hypotheses.md`, cited with
  `--experiment <id>`.
- Never touch the holdout split (no runs, no prompt iteration) until a final configuration
  is confirmed.
- No live eval run (`python -m evals.run ... --confirm`) without the owner's explicit
  approval. Never run one on your own initiative, and never in CI.
- The dataset hash in `tests/test_eval_dataset.py` changes only deliberately, never to
  silence a failure. Model-side modules never import `rules`, `engine` or `pipeline`; the
  context is computed in `pipeline.py`.

Model-call rules (see `docs/architecture.md`):
- One injected `MessagesClient`; no module-level client, no client per call. Non-streaming.
- Default model `claude-haiku-5-5`. Send no `temperature`/`top_p`/`top_k` (rejected by the
  model and absent from SDK 2.x) and no assistant prefill.
- Only `end_turn` + schema-valid output is `valid`; every other outcome is stored, never used.
- Thinking blocks are counted (`thinking_block_count`), never read: no thinking text,
  signature or redacted data is stored or logged. `thinking_tokens` is the count the API
  reports; a missing count stays `None`, never `0`.
- Prompts are versioned and ship inside the package, in
  `src/agent_transaction_monitoring/prompts/classifier/`. Changing a prompt means adding
  `system_vN.md` and a manifest entry, never changing an existing hash.

## Commands

```bash
uv sync --locked          # install from the committed lockfile
uv run pytest -q          # tests (offline, no credentials)
ATM_LIVE_TESTS=1 uv run --env-file .env pytest -m live -q -s   # one real API call; never in CI
uv run ruff check .       # lint
uv run ruff format .      # format
uv run mypy               # type check (strict: src, tests, scripts, evals)
uv lock --check           # lockfile in sync with pyproject.toml
uv build --wheel -o dist && uv run --isolated --no-project --python 3.12 \
  --with dist/*.whl python -I scripts/check_wheel_prompts.py   # prompts ship in the wheel
gitleaks git --redact --verbose .   # secret scan, full history (gitleaks 8.30.1)
uv run --env-file .env python -m evals.run --experiment 1 --prompt v2 --split dev --runs 3 \
  --model claude-haiku-5-5 --effort low   # eval plan only; --confirm calls the API (approval)
uv run python -m evals.report evals/runs/<dir>   # rebuild a run's report offline
```

CI (`.github/workflows/ci.yml`) runs the same commands except the live ones (the live test
and the eval runner). Keep the two in sync. Every action
is pinned to a full commit SHA with the release as a trailing comment (`@<sha> # vX.Y.Z`),
never a tag. Dependabot updates those pins with a cooldown of 14 days for every update, and the
uv lockfile with a cooldown of 7 days for patch and minor and 14 for major; the gitleaks version
and checksum in CI are bumped by hand.

## Dependency PRs (standing policy)

Review every dependency update (Dependabot or manual) one PR at a time, and report:

1. **Cooldown.** The proposed version was published at least 7 days before the PR
   (14 for a major). Give the release date from PyPI or the GitHub release. For a range
   update, also say which versions the new range admits that are younger than that.
2. **Changelog.** Read the release notes for every version between the current and the
   proposed one. For pydantic and pydantic-core, flag any change to strict mode, frozen
   models, `extra="forbid"` or validation behaviour: the core principle relies on them.
3. **Build backend and tooling ranges** (e.g. `uv_build` in `[build-system]`). Report what
   changed in each new minor. Keep the range to the minimum needed for the uv version CI
   pins, and move the range and that pin together.

Merge only when 1 and 2 pass, one PR at a time, with CI green on `main` after each merge.
Closing a Dependabot PR makes Dependabot skip that version, so close only to reject it.

## Audits

- Every audit report is saved verbatim in `docs/audits/` (`phase-1.md`, `phase-1.1.md`, ...;
  a targeted re-audit of fixes as `phase-N-reaudit.md`).
  Fix prompts, commits and PRs reference the report and its finding ids (A1, A2, ...).
- Re-audit only when a fix modifies the core-principle controls: `DecisionSource`,
  `AlertDecision` construction in `engine.py`, `ModelAssessment` and its validator, output
  parsing and validation in `assessment.py`, and the isolation scans
  (`tests/isolation_scan.py`, `tests/test_decision_isolation.py`). Otherwise each fix needs
  a test that fails on the old code.

## Conventions

- Python 3.12, src layout: `src/agent_transaction_monitoring/`.
- Domain models are Pydantic v2, `frozen=True`, `extra="forbid"`, `strict=True`.
- Money is `int` atomic units. Supported currencies and their decimal scales live only in
  `CURRENCY_DECIMALS`; unknown currencies are rejected. Never use floats.
- Timestamps are timezone-aware (`AwareDatetime`).
- Ruff, line length 100. mypy `strict = true` with the pydantic plugin; never loosen it.
  A `type: ignore` must name its error code and is only for tests that deliberately pass
  wrong types to check that the runtime rejects them.
- Never write secret-key prefixes as literals in commits, docs or code (see `lessons.md`).
- Tests must run offline: `tests/conftest.py` blocks sockets. Mark anything needing external
  services `@pytest.mark.integration`.
- All data is synthetic. No real customer data, no real sanctions lists.
- Docs must not claim capabilities that are not implemented.
- Derived ids (alerts, assessments) go through `domain.derived_id`; never build them with
  string formatting, or the readable and hashed namespaces can collide.
- A non-valid assessment logs only the fields in `assessment.LOG_FIELDS`. Never log the
  memo, the prompt, raw model output or SDK error text. `transaction_id` is the only
  transaction field allowed, as a structured field, never in the message text.
- Never read or commit `.env`; `.env.example` holds placeholders only.
