# Agent-Transaction-Monitoring

Compliance monitoring (AML / Know-Your-Agent) for payments initiated by autonomous AI agents.
It is the counterpart to [AlvLeoAI/Agent-Payments-Lab](https://github.com/AlvLeoAI/Agent-Payments-Lab)
and will later consume that project's sanitized audit exports.

Built incrementally alongside the Claude Academy course *Building with the Claude API*.

## Status: Phase 2a (eval dataset, prompt v2 and code graders)

What exists today:

- Typed, immutable domain contracts: `AgentIdentity`, `Mandate`, `Transaction`, `Alert`,
  `AlertDecision` (`src/agent_transaction_monitoring/domain.py`).
- A deterministic rule engine with six rules: missing mandate, inactive mandate, payee not
  allowed, per-transaction limit, rolling period limit, and possible structuring. It raises
  alerts and makes the initial decision (`rules.py`, `engine.py`).
- An optional Claude assessment per alerted transaction, using structured outputs. It is
  stored as an immutable `ModelAssessment` audit record with the served model, request id,
  prompt version and hash, token usage, integer cost, raw output and a validation status
  (`assessment.py`). It is evidence for reviewers and never changes a decision.
- Versioned system prompts with a hash manifest, shipped inside the package
  (`src/agent_transaction_monitoring/prompts/classifier/`). Prompt v2 also gives the model
  the paying agent's own mandate and a bounded summary of its recent payments, never their
  memos. `v1` stays the default. Every assessment records the SHA-256 of the exact user
  message it sent.
- A labeled eval dataset: 15 seed scenarios with author-written labels
  (`docs/eval/seed-scenarios.md`), expanded deterministically into 180 variants (8 dev and
  4 holdout per seed), each checked against its seed's invariant and expected rules.
- Code graders and a live eval runner with a budget guard, in a top-level `evals` package
  that is not shipped in the wheel. Experiment 1 (prompt v1 vs v2) has been run and its
  results audited (`docs/audits/phase-2a.md`, `docs/audits/phase-2a-reaudit.md`); they are
  recorded in `docs/eval/experiment-hypotheses.md`.
- Synthetic fixtures: normal, out-of-mandate, structuring-like, and a prompt-injection memo
  (`tests/fixtures/`).
- An explicit currency allow-list (`USDC`, `SIM-USDC`) with per-currency decimal scales.
- Offline tests with a fake Claude client, lint, format check, strict type checking, a
  full-history secret scan, and CI.

## Limits

This is a portfolio project, not a compliance product. Today it does **not**:

- report model quality beyond one audited experiment: Experiment 1 measured one model on
  the dev split, and the holdout split has not been run (see
  `docs/eval/experiment-hypotheses.md`);
- let a model assessment influence any decision (there is no policy step that reads one);
- screen against sanctions lists or use any real customer data;
- ingest Agent-Payments-Lab exports, persist data, or expose an API.

## Core principle

Alert decisions are application-owned. Deterministic rules and thresholds decide whether an
alert is raised. Model output is untrusted: it is validated against a schema, stored
separately as `model_assessment`, and can never directly change an alert decision without
passing application policy. See [docs/architecture.md](docs/architecture.md).

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

```bash
uv lock --check                       # lockfile matches pyproject.toml
uv sync --locked
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest -q
gitleaks git --redact --verbose .     # needs gitleaks 8.30.1 installed
uv build --wheel -o dist && uv run --isolated --no-project --python 3.12 \
  --with dist/*.whl python -I scripts/check_wheel_prompts.py   # prompts ship in the wheel
```

Tests run offline and need no credentials; network access is blocked inside the test run,
and the Claude client is replaced by a fake. CI runs the same checks on every push to
`main` and every pull request; `.github/workflows/ci.yml` is the source of truth, and
`tests/test_docs.py` fails if this list falls behind it.

### Calling Claude

The model defaults to `claude-haiku-5-5`. Configuration comes from `ATM_*` environment
variables (see [docs/architecture.md](docs/architecture.md#configuration)); the API key comes
from `ANTHROPIC_API_KEY`, which the Anthropic SDK reads itself. Neither the SDK nor the
settings read `.env`, so keep the key in a git-ignored `.env` (see `.env.example`) and let uv
load it for a single command, without exporting it into your shell:

```bash
ATM_LIVE_TESTS=1 uv run --env-file .env pytest -m live -q -s
```

The live smoke test is skipped by default and always skipped in CI. It assesses one benign
transaction and passes only if the assessment is `valid`; `-s` prints its status, stop
reason, token usage and cost. It checks that the round trip works, not how good the answer
is.

In code:

```python
from datetime import UTC, datetime

from agent_transaction_monitoring.assessment import TransactionAssessor
from agent_transaction_monitoring.llm_client import build_messages_client
from agent_transaction_monitoring.pipeline import monitor_transaction
from agent_transaction_monitoring.prompts import load_classifier_prompt
from agent_transaction_monitoring.settings import Settings

settings = Settings()
assessor = TransactionAssessor(
    build_messages_client(settings),  # create once at startup and reuse
    settings,
    load_classifier_prompt(settings.prompts_dir, settings.prompt_version),
    clock=lambda: datetime.now(UTC),
)
result = monitor_transaction(tx, mandates, history, now=datetime.now(UTC), assessor=assessor)
result.decisions  # from the rule engine only
result.assessment  # advisory ModelAssessment, or None if no alert was raised
```

## Evals

The offline layer runs with the rest of the tests (`uv run pytest -q`): the seed loader,
the variant generators and the pinned dataset hash, the check that every variant fires
exactly its seed's expected rules, the v2 user message, the graders on synthetic records,
and the runner driven by a fake client. None of it needs credentials or the network.

The live runner calls Claude on every variant of a split and grades the answers. It is never
run in CI. Without `--confirm` it only prints the plan: the number of calls and an estimated
cost.

```bash
uv run --env-file .env python -m evals.run --experiment 1 --prompt v2 --split dev --runs 3 \
  --model claude-haiku-5-5 --effort low
```

Add `--confirm` to make the calls. `--max-cost-micro-usd` caps the spend (by default, the
printed worst-case estimate); the runner stops before a call that could cross the cap and
keeps every record written so far. Output goes to a timestamped directory under
`evals/runs/` (git-ignored, except the run directories of Experiments 1, 2 and 3, which are
committed): one JSONL file per run, `config.json` and `report.md`. Each
run names the experiment it tests (`--experiment`, required) and cites the committed
hypotheses document (`--hypotheses`, by default `docs/eval/experiment-hypotheses.md`) at
the latest commit that touched it. It refuses to run if that document has uncommitted
changes or if the cited version has no `## Experiment <id>` section for the experiment.
To rebuild a report offline:

```bash
uv run python -m evals.report evals/runs/<run directory>
```

The report keeps each metric separate (per seed, per typology, negative-control false
positives, S08 risk inflation, refusal and invalid-output rates, consistency across runs,
cost) and lists every failed case. The holdout split is kept for final checks and is never
used to iterate on prompts. See [docs/architecture.md](docs/architecture.md#evals-phase-2a).

## Docs

- [Architecture](docs/architecture.md)
- [Model selection and capacity](docs/architecture.md#model-selection-and-capacity-hypothetical-scenario):
  a hypothetical scenario (200 agents, 50 payments a day each, 2% alerting), not production data.
- [Threat model](docs/threat-model.md)
