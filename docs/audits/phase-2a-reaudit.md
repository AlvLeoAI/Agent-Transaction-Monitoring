MERGE
Targeted re-audit of PR #14 (`main...191b9a6`, fix commits `7dd35b4..191b9a6`: `0212184`, `fabd54d`, `b3128a8`, `e285c87`, `191b9a6`), covering findings A1–A5 from phase-2a.md only. Note: the local checkout `HEAD` (`628212d`) is one commit ahead of `191b9a6` and differs solely in experiment-hypotheses.md; all other files are identical to `191b9a6`, and `docs/eval/experiment-hypotheses.md` was verified specifically at `191b9a6` via `git show 191b9a6:...`. Offline validation ran clean (`uv run pytest -q`: 908 passed, 1 skipped; `uv run mypy`: 45 source files, 0 issues; `uv run ruff check .`; `uv run ruff format --check .`; `uv lock --check`; `gitleaks git --redact --verbose .`: 34 commits, 0 leaks).
Findings status (A1–A5)
A1 — CLOSED

* Fix commit: `0212184`
* What changed: Added `f"{PACKAGE}.rules"` to `MODEL_FORBIDDEN` in test_decision_isolation.py and updated architecture.md so it accurately states that `rules`, `engine`, and `pipeline` are forbidden and notes the post-audit addition.
* Proving test: `test_scan_rejects_a_model_side_import_of_rules` (test_decision_isolation.py) and `test_model_side_never_refers_to_decisions` (test_decision_isolation.py).
* Six import forms verified: Confirmed all six forms in `RULES_IMPORTS`—`absolute module` (`import agent_transaction_monitoring.rules`), `absolute name` (`from agent_transaction_monitoring.rules import window_transactions`), `aliased module` (`from agent_transaction_monitoring import rules as r`), `relative module` (`from . import rules`), `relative name` (`from .rules import applicable_mandate`), and `parent relative` (`from ..rules import window_transactions` in `prompts.loader`)—are rejected by `model_side_violations`.
* Fails on old code (`7dd35b4`): Verified against `7dd35b4`'s `MODEL_FORBIDDEN = (f"{PACKAGE}.engine", f"{PACKAGE}.pipeline")`: all six import forms return `{}` (0 violations caught) and fail the test.

A2 — CLOSED

* Fix commit: `e285c87`
* What changed:
   * hypotheses.py replaces `git log --diff-filter=A --reverse` with `git log -n 1 --format=%H %cI -- <rel>` (the latest commit touching the document), checks `has_experiment_section` (`^## Experiment <escaped_id>(?=[:\s]|$)`) against `git show <commit>:<rel>`, validates `experiment` against `EXPERIMENT_ID_PATTERN`, and normalizes both absolute and relative paths via `_relative` so out-of-repository paths raise `HypothesesError`.
   * run.py adds a required `--experiment` flag, forwards `(args.hypotheses, args.experiment)` to `resolve`, and refuses with exit code `1` before building any client or creating any output directory when `HypothesesError` is raised.
   * report.py emits an `experiment` row when `config.hypotheses.experiment` is present while preserving byte-identical report rebuilding for Experiment 1's pre-flag runs (`experiment=None`).
   * CLAUDE.md, README.md, and architecture.md match the updated behavior.
* Proving tests:
   * `test_a_run_cites_the_latest_commit_that_touched_the_document`, `test_an_experiment_without_a_section_in_the_cited_commit_is_refused`, `test_the_section_heading_must_name_exactly_that_experiment`, `test_a_malformed_experiment_id_is_refused`, `test_absolute_and_relative_paths_are_normalized`, and `test_a_path_outside_the_repository_is_refused` (test_eval_hypotheses.py).
   * `test_the_hypotheses_and_experiment_flags_reach_the_resolver`, `test_the_experiment_flag_is_required`, and `test_experiment_1_keeps_its_recorded_citation` (test_eval_runner.py).
   * `test_report_names_the_experiment_when_the_run_has_one` (test_eval_graders.py).
   * Also verified end-to-end with `evals.run.main` wired to the real `evals.hypotheses.resolve` on a two-commit throwaway repo: `--experiment 2` prints the plan citing the second (latest) commit, and `--experiment 99` (section absent from that commit) exits with code `1` and refuses to run.
* Fails on old code (`7dd35b4`): Verified against `7dd35b4`: `evals/hypotheses.py:resolve` cites commit 1 (creation commit) instead of commit 2 (latest), raises bare `ValueError` instead of `HypothesesError` on an outside absolute path, and has no experiment-section check; `evals/run.py:parse_args(["--prompt", "v2"])` succeeds without `--experiment`.

A3 — CLOSED

* Fix commit: `fabd54d`
* What changed: `AssessmentContext.build` (domain.py) now rejects a mandate whose `mandate_id != tx.mandate_id` or `currency != tx.currency`, and any prior transaction that is `tx` itself or has a different `agent_id`, `mandate_id`, or `currency`.
* Proving tests: `test_context_refuses_a_mandate_the_transaction_does_not_name`, `test_context_refuses_a_mandate_in_another_currency`, and `test_context_refuses_a_prior_payment_that_is_not_the_agents_own` (5 parametrized cases in `FOREIGN_PRIORS`) in test_context.py, alongside `test_context_refuses_another_agents_mandate` (test_context.py) updated so it still reaches `_consistent`.
* Fails on old code (`7dd35b4`): Verified against `7dd35b4`'s `AssessmentContext.build`: all 8 sub-cases across those 7 test items (`mandate_id=None`, `mandate_id="m-other"`, `currency="SIM-USDC"`, and all 5 `FOREIGN_PRIORS` cases) silently succeeded instead of raising `ValueError`.
* Assessment of Note D60 (constructor vs `build()`): No real gap given current callers. A repository-wide `git grep AssessmentContext` confirms zero callers anywhere in `src/`, `evals/`, `tests/`, or `scripts/` invoke `AssessmentContext(...)` directly; every production, eval, and test site constructs contexts through `AssessmentContext.build(...)` (via `pipeline.assessment_context` in pipeline.py, which also pre-filters with `rules.applicable_mandate` and `rules.window_transactions`, or via `no_context` / `build(tx, None, ())`). Because `PriorTransaction` intentionally omits `agent_id`, `mandate_id`, and `currency` (alongside `memo`), `AssessmentContext.__init__` cannot check prior-payment ownership without reintroducing those fields onto `PriorTransaction`. (Minor note for future direct callers only, not a current gap: `build_user_message_v2` in assessment.py checks `context.agent_id` and `context.evaluated_at` but not `context.mandate.mandate_id`/`currency`, so reusing a `context` built for one transaction with a different same-agent, same-timestamp transaction in another mandate or currency would not be caught there; current callers always build the context from the exact `tx` immediately before calling `assess`.)

A4 — CLOSED

* Fix commit: `b3128a8`
* What changed: check_wheel_prompts.py now fails with exit code `1` if `importlib.util.find_spec("evals") is not None` (under CI's `python -I`, the checkout is excluded from `sys.path`, so finding `evals` means it shipped in the wheel).
* Proving tests: `test_the_check_fails_when_evals_is_importable` and `test_the_check_passes_when_evals_is_absent` in test_wheel_check.py.
* Fails on old code (`7dd35b4`): Verified against `7dd35b4`'s `scripts/check_wheel_prompts.py`: `main()` returns `0` when `evals` is importable from the test environment, failing `test_the_check_fails_when_evals_is_importable`.

A5 — CLOSED

* Fix commit: `191b9a6`
* What changed: architecture.md now reads "in exact seconds (with microsecond decimals when non-zero)", and experiment-hypotheses.md (verified at `191b9a6`) replaces bare `pull request #14` with `[AlvLeoAI/Agent-Transaction-Monitoring#14](https://github.com/AlvLeoAI/Agent-Transaction-Monitoring/pull/14)`.
* Proving tests: `test_pr_and_issue_references_name_their_repository` and `test_architecture_describes_window_gaps_as_they_are_rendered` in test_docs.py.
* Fails on old code (`7dd35b4`): Verified against `7dd35b4`: `docs/architecture.md` contains `"in whole seconds"`, and `BARE_REFERENCE.findall` matches `['#14']` in `docs/eval/experiment-hypotheses.md` (returning `[]` at `191b9a6`).

Claims verified

* All five findings A1–A5 from phase-2a.md are closed in `7dd35b4..191b9a6` with targeted tests that fail against `7dd35b4` and pass at `191b9a6`.
* No regressions were introduced to core-principle controls (test_decision_isolation.py), Experiment 1's committed runs still validate and rebuild byte-identically (test_eval_runner.py), and no secrets or typing relaxations were introduced (`mypy`, `ruff`, `gitleaks`).
