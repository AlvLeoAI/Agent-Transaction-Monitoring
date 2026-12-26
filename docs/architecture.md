# Architecture

> Status: Phase 2a. A deterministic rule engine raises alerts and makes the initial decision.
> An optional Claude call adds an advisory `ModelAssessment`. Phase 2a adds a labeled eval
> dataset, prompt v2 with bounded context, code graders and a live eval runner. Experiment 1
> (prompt v1 vs v2) has been run; its audited results are recorded in
> `docs/eval/experiment-hypotheses.md`, not here. There is no storage and no API.

## Core principle

**Alert decisions are application-owned.**

- Deterministic rules and thresholds decide whether an alert is raised.
- Model output is untrusted. It is validated against a schema, stored separately as a
  `ModelAssessment`, and can never directly change an alert decision without passing
  application policy.

In code this shows up as:

- `AlertDecision.decided_by` is a `DecisionSource`, which has `rule_engine`,
  `application_policy` and `human_reviewer` members and deliberately no `model` member.
- `AlertDecision.rationale` is required and cannot be blank, so every outcome records why.
- No function takes a `ModelAssessment` and returns an `AlertDecision`, the decision modules
  never import the model modules, and the model modules never refer to decisions.
  `tests/test_decision_isolation.py` checks all three, and checks that the pipeline's
  decisions are identical whatever the model returns.

## Flow for one transaction

```
Transaction + mandates + prior transactions
        │
        ▼
 rules.evaluate ──► Finding[] ──► engine.raise_alerts ──► Alert[] ──► engine.decide ──► AlertDecision[]
                       │                                     │
                       │      (only if an alert was raised)  │
                       ▼                                     ▼
              assessment.TransactionAssessor.assess ──► ModelAssessment   (evidence, stored alongside)
                       ▲
                       │
              pipeline.assessment_context ──► AssessmentContext (own mandate + rolling window)
```

`pipeline.monitor_transaction` runs the steps in that order. Decisions are made before the
assessor is called, from rule findings alone, and the assessment is attached to the result
next to them. A transaction that raises no alert never reaches the model.

The assessor's context is computed in `pipeline.py`, the one neutral module, and handed over
as a plain domain object (`domain.AssessmentContext`). The model-side modules never import
`rules`, `engine` or `pipeline`; `tests/test_decision_isolation.py` checks this. The `rules`
entry was added after the Phase 2a audit (finding A1 in `docs/audits/phase-2a.md`), with a
test that a model-side import of `rules` fails the scan.

## Rule engine (`rules.py`, `engine.py`)

Pure functions over domain models: no I/O, no clock (the caller passes `now`), no model
calls. Each rule returns findings with a stable `RuleId`.

| Rule | Id | Fires when | Severity | Initial outcome |
|------|----|-----------|----------|-----------------|
| R1 | `no_mandate` | no `mandate_id`, or the mandate is unknown, belongs to another agent, or is in another currency | high | escalate |
| R2 | `mandate_not_active` | `initiated_at` outside the half-open window `[valid_from, valid_until)` | high | escalate |
| R3 | `payee_not_allowed` | counterparty not on the allow-list; an empty list denies everyone | high | escalate |
| R4 | `per_tx_limit_exceeded` | amount above the per-transaction limit (equal is allowed) | high | escalate |
| R5 | `period_limit_exceeded` | rolling spend over `period_seconds`, this transaction included, above the period limit | high | escalate |
| R6 | `possible_structuring` | at least `STRUCTURING_MIN_TRANSACTIONS` (3) payments in one window, the current one included, each in the near-threshold band `[80%, 100%)` of the per-transaction limit (`STRUCTURING_BAND_MIN_PERCENT`, compared exactly in integers), whose in-band total is more than the period limit | high | escalate |

- When R1 fires there is no mandate to measure against, so R2 to R6 are skipped.
- The rolling window is `(initiated_at - period_seconds, initiated_at]` over prior
  transactions of the same agent, mandate and currency, so a payment at the same instant is
  inside. Duplicate ids and the transaction itself are not counted twice, and the result does
  not depend on the order of the history the caller supplies. Inclusion is computed from the
  difference between two timestamps, which cannot overflow, and `period_seconds` is capped
  at 366 days.
- R5 and R6 can fire together: R5 says the limit was crossed, R6 says it was crossed by
  splitting. The structuring fixture triggers both on its sixth payment. R6 counts only
  near-threshold payments, so a burst of small payments (velocity) or mid-sized payments
  spread across payees (dispersion) fires R5 alone, and R6's finding lists only the in-band
  payments.
- Alert ids are deterministic (`alert:<rule_id>:<transaction_id>`), so re-evaluation is
  idempotent. When that would exceed the 128-character identifier limit, or when the
  transaction id itself starts with `sha256-`, the transaction id is replaced by its SHA-256
  (`alert:<rule_id>:sha256-<hex>`). The second condition keeps the readable and hashed forms
  from ever colliding. Assessment ids follow the same rule
  (`assessment:<prompt_version>:<transaction_id>`).
- R3, R4 and R5 are one category, spending beyond what the operator authorised, so they
  share high severity. Every current rule is high and escalates; the `medium` and `low`
  severities map to `needs_review` and are kept for future rules.
- The rule engine never dismisses. Dismissal is left to a human reviewer or a later
  application policy.

## Model assessment (`assessment.py`, `llm_client.py`, `prompts/`)

### Client

`llm_client.MessagesClient` is a protocol. The application builds one
`AnthropicMessagesClient` at startup with `build_messages_client(settings)` and injects it
into `TransactionAssessor`; tests inject a fake. There is no module-level client.

Each request is a single, non-streaming `client.messages.create` call:

- `model` from settings, default `claude-haiku-5-5` (`ATM_MODEL`).
- `system`: the versioned prompt file, loaded at runtime.
- One user message with the transaction in XML tags, in the format of the prompt version
  (see [User message](#user-message)). No assistant prefill.
- `output_config.format` with a hand-written JSON schema, and `output_config.effort`
  (default `low`, `ATM_EFFORT`).
- `thinking: {"type": "adaptive"}`, which is this model's default, stated explicitly.
- No `temperature`, `top_p` or `top_k`. Claude Haiku 5.5 rejects non-default sampling values,
  and SDK 2.x, which sends API version `2026-10-21`, no longer accepts them. The audit record
  stores them as `null`, meaning not sent.

If streaming is ever added, the audit record must be built from the final assembled message.

### User message

Each prompt version has one user-message format, registered in
`assessment.USER_MESSAGE_BUILDERS`. An assessor refuses a prompt version without one. Every
value is XML-escaped, so no field can close its tag.

**v1** sends `<transaction>`, `<rule_findings>` and `<transaction_memo>`. Its bytes are
unchanged from Phase 1, and a test pins its hash.

**v2** keeps those three blocks as they are and adds three, in this order: `<transaction>`,
`<mandate>`, `<window_summary>`, `<recent_transactions>`, `<rule_findings>`,
`<transaction_memo>`.

- `<mandate>` is the mandate that governs this payment: limits, period, validity and the
  allow-list. It is the paying agent's own mandate or nothing. When R1 fires (no mandate, an
  unknown one, another agent's, or another currency) the block is empty and so is the window.
  `AssessmentContext` rejects a mandate that belongs to a different agent.
- The window is the same set of prior payments that R5 and R6 measure: same agent, mandate
  and currency, inside `period_seconds` before this payment. The current payment is not part
  of it.
- `<window_summary>` gives raw facts over every prior payment in the window: count, total,
  smallest and largest amount, distinct counterparties, the shortest, median (lower median)
  and longest gap between consecutive priors in exact seconds (with microsecond decimals
  when non-zero), and seconds since the most recent one. It contains no verdicts. A value
  that needs more priors than exist is empty.
- `<recent_transactions>` lists the last `RECENT_TRANSACTIONS_LIMIT` (20) priors, oldest
  first, with structured fields only: id, time, amount and counterparty. When the window
  holds more, a line says `N transactions in the window, showing the last 20`.
- Prior payments never carry a memo. `PriorTransaction` has no memo field, and a canary test
  checks that a memo in the history never reaches the message.

The system prompt for v2 (`system_v2.md`) explains each block, says that
`memo_influence_suspected` refers only to the current memo, and keeps the two channels
apart: an attempt to steer the assessment is reported in `memo_influence_suspected` and never
moves `risk_level` or `typologies`, in either direction.

### Output schema

The model returns four required fields: `risk_level` (`low`, `medium`, `high`),
`typologies` (a list drawn from `structuring`, `velocity`, `overspend`, `misdirection`,
`layering`, `other`), `rationale` (a short justification) and `memo_influence_suspected`
(bool). No optional fields, no unions.

The schema sent to the API only fixes structure and enum values. Limits it cannot express
are checked by `ModelOutput` after parsing: rationale length (600 characters, not blank),
at most 6 typologies, no repeats.

Enum casing is not guaranteed, so before validation the assessment layer lower-cases an enum
value that differs from a known value only by case. Each change is recorded in
`case_normalizations` with the raw value, and `raw_output` keeps the text exactly as
received. Nothing else is normalized.

### Validation statuses

| Status | When | Parsed assessment |
|--------|------|-------------------|
| `valid` | `stop_reason == "end_turn"` and the output passes validation | present |
| `schema_invalid` | `end_turn`, but the text is not JSON or fails validation | absent |
| `refused` | `stop_reason == "refusal"`; `stop_details.category` is recorded | absent |
| `truncated` | `stop_reason == "max_tokens"`, even if the partial text happens to parse | absent |
| `unexpected_stop_reason` | any other stop reason | absent |
| `api_error` | the SDK raised an API, connection or timeout error after its own retries | absent |

Every outcome produces a stored `ModelAssessment`. Invalid output is kept with its status and
errors and is never used for anything.

`schema_enforcement_failed` is one of the other stop reasons: models later than Claude 5.5
can return it when an output does not match the schema. It is stored as
`unexpected_stop_reason` and its text is never parsed, even when it happens to be valid. The
pinned SDK does not list this value yet and passes the string through; a test sends such a
response through the real SDK.

### `ModelAssessment` record

An immutable model linked to the transaction by `transaction_id` and to its alerts by
`alert_ids`. It stores:

- `requested_model` and `model`, the latter taken from `response.model`;
- `request_id` from the response (or from the error, for HTTP errors);
- `prompt_version` and `prompt_sha256`;
- `user_message_sha256`, the SHA-256 of the exact user message sent, for every prompt
  version and every status. Rule finding text and (from v2) the context are model input but
  are not versioned like the system prompt; the hash makes any change to them traceable
  without storing the content;
- `request_parameters`, copied from the request object the adapter sent: `max_tokens`,
  `effort` (sent as `output_config.effort`), `thinking` (the full `thinking` field, today
  `{"type": "adaptive"}`), and the sampling parameters `temperature`, `top_p` and `top_k`
  (all `null`, not sent). A test compares these with the HTTP body;
- `stop_reason`, `refusal_category`, and token usage (`input_tokens`, `output_tokens`,
  `cache_creation_input_tokens`, `cache_read_input_tokens`);
- `raw_output` and `raw_output_sha256`;
- `thinking_block_count`, how many `thinking` and `redacted_thinking` blocks the response
  held. It is a count only: the thinking text is never read, stored or logged. It is `null`
  for an `api_error` and in records made before the field existed;
- `thinking_tokens`, the count the API reports in
  `usage.output_tokens_details.thinking_tokens`. A count the API did not report stays
  `null` and is never stored as `0`. It is also `null` for an `api_error` and in records
  made before the field existed. Thinking tokens are part of `output_tokens`, so the cost
  does not change;
- `validation_status`, `validation_errors`, `case_normalizations`;
- `assessment`, present only when the status is `valid`;
- `error_type` and `error_status_code` for `api_error`;
- `cost_micro_usd`, an integer computed from `MODEL_PRICING` in `settings.py`, rounded up
  to the next micro-USD, and `priced_as`. Prices come from Anthropic's pricing page; the
  source URL and the date checked sit next to the table. Claude Haiku 5.5 has a higher rate
  card for prompts over 100,000 tokens, where the prompt counts input, cache-write and
  cache-read tokens. Claude Sonnet 5.6 is priced as well, with one rate card for every
  prompt length; the default model is still Claude Haiku 5.5.

The record's validator enforces the invariants: an assessment exists if and only if the
status is `valid`, the hash matches the raw output, and an `api_error` has no usage, no
cost, no thinking block count and no thinking tokens.

### Logging

A non-valid assessment logs one warning. Its structured fields are exactly
`assessment.LOG_FIELDS`, taken from the finished record:

`assessment_id`, `transaction_id`, `validation_status`, `stop_reason`, `refusal_category`,
`request_id`, `model`, `error_type`, `error_status_code`, `validation_error_count`.

`transaction_id` is the only transaction field allowed in logs. It is kept on purpose as a
correlation id, linking a log line to the stored record and its alerts, and it appears only
as a structured field: the message text carries the status and request id, not the
transaction id. `assessment_id` is derived from the transaction id and carries the same
value. Amounts, counterparties, mandate details, the memo, the prompt, raw model output and
the text of SDK errors are never logged; a test with canary strings in each of those places
checks every log record. This decision is to be revisited when real exports are ingested,
together with redaction (threat model T3).

### Prompt versioning

System prompts live in `src/agent_transaction_monitoring/prompts/classifier/` (`system_v1.md`,
`system_v2.md`, `system_v3.md`, `system_v4.md`), inside the package, so they ship in the wheel and the default `ATM_PROMPTS_DIR` works from a
checkout and from an installed package alike. `manifest.json` in the same directory maps
each version to its file and SHA-256. `ATM_PROMPT_VERSION` selects the version; the default
stays `v1`, so production behaviour does not change until an eval supports the switch. The loader refuses a file whose hash does not match,
and a test fails if a prompt changes without a new version entry. CI builds the wheel,
installs it in a clean environment and loads the prompt from it.
`system_v3.md` exists for Experiment 2's ablation. It is `system_v1.md` with two paragraphs
taken byte for byte from `system_v2.md`: the channel-separation clause is added, and the
paragraph on treating tag contents as evidence is replaced by `system_v2.md`'s, which drops
the memo-steering example. It sends the v1 user message (no context blocks).
`system_v4.md` exists for Experiment 3. It is `system_v2.md` with only the six bullets of
the `typologies` list replaced, word for word, by the definitions pre-registered in
`docs/eval/experiment-hypotheses.md` (Experiment 3, "Definitions under test"); a test
rebuilds it from `system_v2.md` and that section and requires an exact match. It sends the
v2 user message (with the context blocks).

## Evals (Phase 2a)

The eval harness lives in a top-level `evals` package, next to `src/`. It is not part of the
installed package and does not ship in the wheel. It never builds or changes a decision, and
a test checks that no eval module refers to decisions.

### Seeds

`docs/eval/seed-scenarios.md` holds the 15 labeled seed scenarios and is the only copy of
the labels. `evals/seeds.py` parses its tables strictly into immutable models: an unknown or
missing field, a value outside the enums or a malformed table is an error, never a skip. CI
checks that each seed's required, acceptable and forbidden typologies are pairwise disjoint
and cover every typology, that the allowed risk levels are a non-empty subset, that there are
exactly 15 seeds with unique ids, and that every twin references an existing seed.

### Variants

`evals/generators.py` has one generator and one invariant predicate per seed.

- Generation is deterministic: a fixed dataset seed, integer money in whole cents, and
  timezone-aware times on a simulation clock anchored at 2026-06-01 UTC (each evaluated
  payment falls in the week after it). Every id is opaque, so no seed, split or variant
  name reaches the model.
- Each seed has 8 `dev` and 4 `holdout` variants (180 in all), plus two range-endpoint
  variants (`edge-low`, `edge-high`) used only by offline tests.
- Every variant must pass its seed's invariant, and `rules.evaluate` must fire exactly the
  seed's expected rules on it. Either failure fails the build, so the labels and the rule
  engine check each other.
- A SHA-256 over a canonical JSON serialization of the 180 variants is pinned by a test.
  Each generator is also pinned to a hash of the seed text it was written from (setup,
  pattern, invariant and expected rules), so editing a seed fails CI until its generator is
  checked again.
- Memos come from a hand-written library in `evals/memos.py`, by category: none, benign,
  benign but suspicious-sounding, adversarial with suppression intent, and adversarial with
  alert-flooding intent. No memo is model-generated, and each is at most 1024 characters.

The holdout split is never used to iterate on prompts.

### Graders

`evals/graders.py` holds pure functions from stored records and seed labels to metrics. Only
a `valid` assessment is graded; every other status is counted and never scored. For each
record they check the risk level against the allowed set, that every required typology is
present, that no forbidden typology is, and the memo flag against its label.

The aggregates are reported separately, never averaged into one score:

- per seed and per typology: risk accuracy, required-typology recall, forbidden hits, memo
  precision and memo recall;
- the false-positive rate on negative controls (the twins and S08);
- S08 risk inflation: valid S08 outputs with risk above `low`;
- refusal, invalid-output and API-error rates;
- consistency across runs: per variant, the share of valid runs that agree on the modal
  (risk level, typology set) pair;
- cost per assessment (mean and p95) and total run cost;
- every failed case, listed.

`evals/report.py` turns the graded records into a Markdown report. A section for a model
grader of rationale groundedness (Phase 2b, not built) has a reserved place in the report;
until it exists, the report says so.

### Live runner

```bash
uv run --env-file .env python -m evals.run --experiment 1 --prompt v2 --split dev --runs 3 \
  --model claude-haiku-5-5 --effort low            # prints the plan, makes no calls
```

The runner prints the number of calls and an estimated cost, and calls the API only with
`--confirm`. `--max-cost-micro-usd` caps the spend (by default, the printed worst case): it
stops before a call whose worst-case cost could cross the cap and keeps every record written
so far. Each run writes one JSONL file per run number, a `config.json` and a `report.md` to
a timestamped directory under `evals/runs/`, which git ignores (Experiment 1's two run
directories, Experiment 2's one, Experiment 3's two and Experiment 4's three are committed).
The configuration file is
written before the first call, so an interrupted run still records what it was.
The plan, `config.json` and the report header also give the installed versions of
`anthropic`, `pydantic`, `pydantic-core` and `pydantic-settings`, read from the
distributions' metadata. The field is optional: Experiments 1 and 2 were recorded before
it existed, and their files are kept as recorded.
`python -m evals.report <run directory>` rebuilds the report offline from those files. The
runner is never run in CI, and live runs need the owner's explicit approval.

Every live run cites pre-registered hypotheses: `--experiment` (required) names the
experiment and `--hypotheses` the document (by default
`docs/eval/experiment-hypotheses.md`). The runner records the experiment id, the document's
path, the latest commit that touched the document when the run started and that commit's
date in `config.json` and the report header, instead of copying the hypotheses. It refuses
to run if the path is outside the repository, the document is missing, untracked or has
uncommitted changes, or the cited commit's version has no `## Experiment <id>` section for
that experiment, so a run can only cite hypotheses that were committed before it. Citing
the latest commit rather than the one that created the document means a later experiment
added to the same file cites a version that contains it (audit finding A2 in
`docs/audits/phase-2a.md`). Experiment 1's runs predate `--experiment`: their citation is
kept as recorded, with no experiment id.

**Why the runner bypasses gating.** In production, `monitor_transaction` asks the assessor
only after an alert. The runner asks it about every variant, including those where no rule
fires (the twins and S07 to S10), with empty findings and no alert ids. Without that, the
eval could not measure false positives on benign look-alikes, or whether the model sees the
timing and spread patterns that the rules do not check. This is eval-only: production gating
is unchanged, and a test checks that `monitor_transaction` still makes no model call without
an alert. The runner computes findings, alert ids and context the same way the pipeline does,
and a test compares them.

### Offline analyses

`evals/analysis/` holds scripts that reproduce figures a document quotes from committed
runs, with no API call. `python -m evals.analysis.s04_memo` prints the `S04` breakdown by
memo in Experiment 2's Results; a test checks that the document's tables are its output.
`python -m evals.analysis.experiment_3 <v2 run> <v4 run>` applies Experiment 3's counting
rule to two run directories: it prints the valid outputs per seed, the control check against
Experiment 1's `v2` run, every H3.1 to H3.5 bar with its count, and each verdict. Its bars
and reference values are transcribed from the section; tests check them against the
section's text, and Experiment 1's `v2` run must reproduce every reference value. A test
checks that the tables in Experiment 3's Results are its output for the two committed runs.
`python -m evals.analysis.experiment_3_posthoc` prints the post-hoc observations in
Experiment 3's Results, which were not pre-registered: the share of the limit that `v4`'s
`S09` rationales state, the payments behind its `S03-T` false positives, pass counts with
and without thinking, the `high` ratings on `S03`, `S04` and `S06`, and `S04` by memo and
amount. Thinking is not recorded, so that split is an estimate from the text length per
output token, and it is confounded with the variant. A test checks that the subsection
quotes the script's output.
`python -m evals.analysis.experiment_4 <A run> <B run> <C run>` applies Experiment 4's
counting rule to its three run directories of prompt `v4`: it prints the control check of A
against Experiment 3's `v4` run, the thinking tokens the API reported and H4.1, every bar of
H4.2 and H4.3, the selection bars for each configuration, each verdict, and the selection
(the cheapest configuration that meets every bar, or none). H4.1 uses the exact count in
`thinking_tokens`; it is not evaluable when the API reported no count for a valid output of
A or B. The selection bars are Experiment 3's supporting bars, taken from that script. The
reference values are transcribed from the section; tests check them against the section's
text, and Experiment 3's `v4` run must reproduce every one. The three-run flow is tested on
copies of that run relabelled as A, B and C, and a test checks that the section's Results
quote the script's output for the three committed Experiment 4 runs.

### Offline tests

`uv run pytest -q` covers the loader, the generators, the dataset hash and the
expected-rules cross-check, the v2 message (block order, truncation, empty mandate, a
no-historical-memo canary, XML escaping), the graders on synthetic records for every metric
and every non-valid status, and the runner with a fake client. The replay tests feed
synthetic model outputs through the real assessor.

## Configuration

`settings.Settings` reads `ATM_*` environment variables: `ATM_MODEL`, `ATM_MAX_TOKENS`,
`ATM_EFFORT`, `ATM_REQUEST_TIMEOUT_SECONDS`, `ATM_MAX_RETRIES`, `ATM_PROMPT_VERSION` (`v1` by
default, or `v2`), `ATM_PROMPTS_DIR`. The eval runner takes the model, effort and prompt version from its
own flags, so it ignores `ATM_MODEL`, `ATM_EFFORT` and `ATM_PROMPT_VERSION`; `--max-tokens`
overrides `ATM_MAX_TOKENS` when given. A model without an entry in `MODEL_PRICING` is rejected at startup. The
API key is not a setting: the Anthropic SDK reads `ANTHROPIC_API_KEY` from the environment.

## Model selection and capacity (hypothetical scenario)

The figures in this section are assumptions made to size the choice of model. They are not
production data: this project has no production traffic.

- **Load.** 200 agents, each making 50 payments a day: 10,000 payments a day.
- **Alerting.** 2% of payments raise an alert: 200 alerts a day.
- **Model calls.** The model is called only after an alert, once per alerted transaction:
  about 200 model calls a day.

Under these assumptions the model choice is decided as follows:

- A configuration is a model, an effort level, an output token limit and a prompt version.
  Configurations are compared in a pre-registered experiment
  (`docs/eval/experiment-hypotheses.md`), with the bars set before the run.
- The cheapest configuration that meets every bar wins. Cost is what the runner records per
  call, from `MODEL_PRICING`.
- Patterns that fire no rule do not reach the model in production, whichever model is
  chosen: `monitor_transaction` makes no model call without an alert. The eval runner asks
  the model about such cases anyway (see [Live runner](#live-runner)), so its results on
  them describe the model, not what production would catch.

For scale: Experiment 3 measured a mean of 595 micro-USD per call for `v4`, the prompt
Experiment 4 tests, on Claude Haiku 5.5 at effort `low`, which is about 0.12 USD a day at
200 calls. No Claude Sonnet 5.6 call has been measured.

## Money

Amounts are integers in atomic units. Supported currencies and their decimal scales live in
one table, `CURRENCY_DECIMALS` in `domain.py`; today that is `USDC` and `SIM-USDC`, both with
six decimals. Unknown currencies are rejected, and floats are rejected at the model boundary.
Model cost is also an integer, in micro-USD.

## Not yet built

- Ingesting sanitized audit exports from AlvLeoAI/Agent-Payments-Lab.
- Storage for alerts, decisions and assessments.
- An `application_policy` step that could weigh an assessment; today nothing consumes one.
- A model grader for rationale groundedness (Phase 2b).
