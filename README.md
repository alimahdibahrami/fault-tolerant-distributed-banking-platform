# Assignment 3 — PRE-SERVER delivery

**Offline status: `PRE_SERVER_READY`. Core status: `LIVE_VERIFICATION_PENDING`.**

This continues the exact W2 delivery (`0238aca`, application commit `d441af6`). W1/W2 evidence and reports are retained. No Docker/Minikube daemon attempts were repeated, no bonuses implemented, and no remote publication performed.

Fresh evidence: **316 automated tests**, **9 real PostgreSQL groups**, CNPG/schema/label checks, official public image-index/vendor verification, and a pinned closure of 18 tested Python runtime packages. These are `PASS_LOCAL`/`PASS_STATIC`, never Kubernetes acceptance.

Start with [PRE_SERVER_FINAL_HANDOFF_FA.md](PRE_SERVER_FINAL_HANDOFF_FA.md). On the future Ubuntu server, from this source root, the first command is read-only:

```bash
bash scripts/assignment3/host_preflight.sh
```

After prerequisites and scope are verified:

```bash
bash scripts/assignment3/run_w2.sh --keep-running
```

The successful live path has not run here. Full [first-server instructions](docs/assignment3/SERVER_FIRST_RUN_FA.md), [operations](docs/assignment3/pre_server/OPERATIONS_FA.md), [troubleshooting](docs/assignment3/pre_server/TROUBLESHOOTING_FA.md), [failure oracles](docs/assignment3/pre_server/FAILURE_ORACLES_FA.md), [release guide](docs/assignment3/pre_server/RELEASE_GUIDE_FA.md), [report](docs/assignment3/pre_server/TECHNICAL_REPORT_FA.pdf) and [matrix](docs/assignment3/pre_server/ACCEPTANCE_MATRIX.md) explain expected results and stop conditions.

Changes include transaction-bound financial replies, stronger cluster/namespace guards, lifecycle cleanup under failures, unique run directories and image tags, source/image proof, required live metric scrapes, credential-safe evidence allowlists, runtime constraints and read-only host checks.

Use a fresh UUIDv4 per logical operation and retry only the identical payload in the same domain. No global UUID registry is claimed. Never reset balances, edit transaction decisions, delete important PVCs/journals, force-promote uncertain databases, or publish without an authorized destination and complete real evidence.

`docs/assignment3/pre_server/BONUS_READINESS_FA.md` documents future B1/B2 dependencies only. Historical W1/W2 handoffs describe earlier stages; the current acceptance result is this PRE-SERVER handoff.
