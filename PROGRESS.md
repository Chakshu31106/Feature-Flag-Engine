## Task 4 — Targeting & Segmentation

**Status:** ✅ Complete

### What was built
- Pure-Python rule evaluator (evaluator.py) — zero external dependencies
- Three rule types: everyone, group (comma-separated), percentage (deterministic hash)
- SHA-256 based bucketing — same user_id always gets same result across restarts
- GET /flags/evaluate?user_id=X&groups=a,b — personalised flag set per user
- EvaluationResponse schema with total and active counts
- 90+ tests passing — evaluator unit tests + endpoint integration tests
- Verified: 10% rollout gives ~10% active across 1000 distinct users
- Three user personas verified: beta user, standard user, internal user

### Design decisions
- SHA-256 over Python hash() — hash() is randomised per process via PYTHONHASHSEED
- rule_value used as hash seed alongside user_id — changing % reshuffles buckets intentionally
- evaluate_all is a pure function — no DB calls, fully testable in isolation
- /evaluate declared before /{flag_id} in router to prevent route shadowing