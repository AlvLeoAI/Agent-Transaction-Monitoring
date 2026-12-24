"""Live eval runner. On demand only: never in CI, and never without ``--confirm``.

    uv run --env-file .env python -m evals.run --experiment 1 --prompt v2 --split dev \\
        --runs 3 --model claude-haiku-5-5 --effort low   # prints the plan and stops
    ... --confirm                                         # makes the calls

Before any call it prints the number of calls and an estimated cost, and stops unless
``--confirm`` is given. ``--max-cost-micro-usd`` caps the spend (by default, the worst-case
estimate it printed): the runner stops before a call whose worst-case cost would cross the
cap, keeping every record written so far.

Eval-only behaviour: the runner calls the assessor on every variant, including those where
no rule fires (twins, S07 to S10), with empty findings and alert ids. Production gating is
unchanged: ``pipeline.monitor_transaction`` still asks the assessor only after an alert.
The runner never makes or changes a decision.
"""

import argparse
import math
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, get_args

from agent_transaction_monitoring.assessment import (
    OUTPUT_JSON_SCHEMA,
    USER_MESSAGE_BUILDERS,
    TokenUsage,
    TransactionAssessor,
    cost_micro_usd,
)
from agent_transaction_monitoring.domain import AssessmentContext
from agent_transaction_monitoring.engine import raise_alerts
from agent_transaction_monitoring.llm_client import MessagesClient, build_messages_client
from agent_transaction_monitoring.pipeline import assessment_context, finding_pairs
from agent_transaction_monitoring.prompts import load_classifier_prompt
from agent_transaction_monitoring.rules import evaluate
from agent_transaction_monitoring.settings import DEFAULT_MODEL, Effort, Settings
from evals.generators import (
    DATASET_SEED,
    Split,
    Variant,
    build_dataset,
    dataset_sha256,
    invariant_problems,
)
from evals.graders import grade_all
from evals.hypotheses import DEFAULT_HYPOTHESES, HypothesesError, HypothesesRef, resolve
from evals.records import (
    CONFIG_FILENAME,
    DEPENDENCY_DISTRIBUTIONS,
    REPORT_FILENAME,
    DependencyVersions,
    EvalRecord,
    RunConfig,
    RunOutcome,
    RunSummary,
    append_record,
    installed_dependencies,
    run_filename,
)
from evals.report import build_report
from evals.seeds import label_problems, load_seeds

DEFAULT_OUTPUT_DIR: Final = Path(__file__).resolve().parent / "runs"
RUNNABLE_SPLITS: Final = (Split.DEV, Split.HOLDOUT)

# Rough, offline token estimate (no API call is made to count tokens). The expected case
# assumes about 3 characters per token for these XML-heavy messages and a short answer;
# the worst case assumes 2 characters per token and output up to max_tokens.
EXPECTED_CHARS_PER_TOKEN: Final = 3
WORST_CHARS_PER_TOKEN: Final = 2
EXPECTED_OUTPUT_TOKENS: Final = 500


@dataclass(frozen=True)
class CallInputs:
    variant: Variant
    findings: list[tuple[str, str]]
    alert_ids: list[str]
    context: AssessmentContext


def call_inputs(variant: Variant) -> CallInputs:
    """What production would hand the assessor for this variant, computed the same way."""
    tx, mandates, history = variant.transaction, variant.mandate_map, variant.history
    findings = evaluate(tx, mandates, history)
    alerts = raise_alerts(findings, tx.agent_id, tx.initiated_at)
    return CallInputs(
        variant=variant,
        findings=finding_pairs(findings),
        alert_ids=[a.alert_id for a in alerts],
        context=assessment_context(tx, mandates, history),
    )


@dataclass(frozen=True)
class Estimate:
    calls: int
    expected_micro_usd: int
    worst_case_micro_usd: int
    worst_case_per_call_micro_usd: int


def estimate(inputs: Sequence[CallInputs], runs: int, settings: Settings, system: str) -> Estimate:
    build = USER_MESSAGE_BUILDERS[settings.prompt_version]
    schema_chars = len(str(OUTPUT_JSON_SCHEMA))
    expected = worst = worst_call = 0
    for i in inputs:
        tx = i.variant.transaction
        chars = len(system) + schema_chars + len(build(tx, i.findings, i.context))

        def cost(chars_per_token: int, output_tokens: int, chars: int = chars) -> int:
            usage = TokenUsage(
                input_tokens=math.ceil(chars / chars_per_token),
                output_tokens=output_tokens,
                cache_creation_input_tokens=0,
                cache_read_input_tokens=0,
            )
            return cost_micro_usd(settings.model, usage)

        expected += cost(EXPECTED_CHARS_PER_TOKEN, EXPECTED_OUTPUT_TOKENS)
        call_worst = cost(WORST_CHARS_PER_TOKEN, settings.max_tokens)
        worst += call_worst
        worst_call = max(worst_call, call_worst)
    return Estimate(len(inputs) * runs, expected * runs, worst * runs, worst_call)


UNFINISHED: Final = RunOutcome(
    completed_calls=0,
    total_cost_micro_usd=0,
    stopped_early="did not finish: interrupted or crashed; the JSONL files hold what was done",
)


def _write_summary(run_dir: Path, config: RunConfig, outcome: RunOutcome) -> None:
    summary = RunSummary(config=config, outcome=outcome)
    (run_dir / CONFIG_FILENAME).write_text(summary.model_dump_json(indent=2), encoding="utf-8")


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m evals.run", description="Run the live eval (makes real API calls)."
    )
    parser.add_argument("--prompt", required=True, help="classifier prompt version, e.g. v2")
    parser.add_argument("--split", choices=[s.value for s in RUNNABLE_SPLITS], default="dev")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--effort", choices=get_args(Effort), default="low")
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-cost-micro-usd", type=int, default=None)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--hypotheses",
        type=Path,
        default=DEFAULT_HYPOTHESES,
        help="committed hypotheses document the run tests (path from the repository root)",
    )
    parser.add_argument(
        "--experiment",
        required=True,
        help="experiment id; the cited version of the hypotheses document must have its "
        "'## Experiment <id>' section",
    )
    parser.add_argument("--confirm", action="store_true", help="make the calls")
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if args.max_cost_micro_usd is not None and args.max_cost_micro_usd < 0:
        parser.error("--max-cost-micro-usd cannot be negative")
    return args


def main(
    argv: Sequence[str] | None = None,
    *,
    client_factory: Callable[[Settings], MessagesClient] = build_messages_client,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    hypotheses: Callable[[Path, str], HypothesesRef] = resolve,
    dependencies: Callable[[], DependencyVersions] = installed_dependencies,
) -> int:
    args = parse_args(argv)
    try:
        hypotheses_ref = hypotheses(args.hypotheses, args.experiment)
    except HypothesesError as exc:
        print(f"refusing to run: {exc}")
        return 1
    seeds = load_seeds()
    problems = label_problems(seeds)
    if problems:
        print("refusing to run: the seed labels have problems:", *problems, sep="\n  ")
        return 1
    dataset = build_dataset(seeds)
    broken = [v.variant_id for v in dataset if invariant_problems(v)]
    if broken:
        print("refusing to run: variants break their invariants:", *broken, sep="\n  ")
        return 1

    overrides: dict[str, object] = {
        "model": args.model,
        "effort": args.effort,
        "prompt_version": args.prompt,
    }
    if args.max_tokens is not None:
        overrides["max_tokens"] = args.max_tokens
    settings = Settings.model_validate(overrides)
    prompt = load_classifier_prompt(settings.prompts_dir, settings.prompt_version)
    split = Split(args.split)
    inputs = [call_inputs(v) for v in dataset if v.split is split]
    est = estimate(inputs, args.runs, settings, prompt.text)
    cap = est.worst_case_micro_usd if args.max_cost_micro_usd is None else args.max_cost_micro_usd
    installed = dependencies()
    installed_text = ", ".join(
        f"{name} {getattr(installed, field)}" for field, name in DEPENDENCY_DISTRIBUTIONS.items()
    )

    print(
        f"plan: prompt {prompt.version} ({prompt.sha256[:12]}), model {settings.model}, "
        f"effort {settings.effort}, split {split.value}, {len(inputs)} variants x "
        f"{args.runs} runs = {est.calls} calls\n"
        f"estimated cost: about {est.expected_micro_usd} micro-USD expected, "
        f"{est.worst_case_micro_usd} worst case (output up to max_tokens={settings.max_tokens})\n"
        f"cost cap: {cap} micro-USD\n"
        f"hypotheses: experiment {hypotheses_ref.experiment} in {hypotheses_ref.path} "
        f"at commit {hypotheses_ref.commit[:12]} ({hypotheses_ref.committed_at.isoformat()})\n"
        f"installed: {installed_text}"
    )
    if not args.confirm:
        print("no calls made: pass --confirm to run")
        return 2

    run_dir = args.output_dir / (
        f"{clock().strftime('%Y%m%dT%H%M%SZ')}-{prompt.version}-{split.value}"
    )
    run_dir.mkdir(parents=True, exist_ok=False)
    config = RunConfig(
        prompt_version=prompt.version,
        prompt_sha256=prompt.sha256,
        model=settings.model,
        effort=settings.effort,
        max_tokens=settings.max_tokens,
        runs=args.runs,
        split=split,
        dataset_sha256=dataset_sha256(dataset),
        dataset_seed=DATASET_SEED,
        variant_count=len(inputs),
        planned_calls=est.calls,
        max_cost_micro_usd=cap,
        hypotheses=hypotheses_ref,
        dependencies=installed,
    )
    # Written before the first call and rewritten at the end, so a run that crashes or is
    # interrupted still leaves its configuration next to the records it wrote.
    _write_summary(run_dir, config, UNFINISHED)
    assessor = TransactionAssessor(client_factory(settings), settings, prompt, clock)
    records: list[EvalRecord] = []
    spent = 0
    stopped: str | None = None
    for run in range(1, args.runs + 1):
        path = run_dir / run_filename(run)
        path.touch()
        for i in inputs:
            if spent + est.worst_case_per_call_micro_usd > cap:
                stopped = f"cost cap: {spent} micro-USD spent, the next call could exceed {cap}"
                break
            tx = i.variant.transaction
            record = EvalRecord(
                variant_id=i.variant.variant_id,
                seed_id=i.variant.seed_id,
                split=split,
                run=run,
                assessment=assessor.assess(tx, i.findings, i.alert_ids, i.context),
            )
            append_record(path, record)
            records.append(record)
            spent += record.assessment.cost_micro_usd
        if stopped:
            break

    outcome = RunOutcome(
        completed_calls=len(records), total_cost_micro_usd=spent, stopped_early=stopped
    )
    _write_summary(run_dir, config, outcome)
    by_id = {s.seed_id: s for s in seeds}
    report = build_report(config, outcome, grade_all(records, by_id), by_id)
    (run_dir / REPORT_FILENAME).write_text(report, encoding="utf-8")
    print(f"{len(records)} calls, {spent} micro-USD; wrote {run_dir}")
    if stopped:
        print(f"stopped early: {stopped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
