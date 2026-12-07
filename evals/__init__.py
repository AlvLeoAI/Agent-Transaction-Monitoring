"""Phase 2 evals: labeled dataset, code graders and the on-demand live runner.

This package sits outside ``agent_transaction_monitoring`` and is not shipped in the wheel.
It reads the product package but never builds or changes an ``AlertDecision``: eval
results are measurements, not inputs to any decision.
"""
