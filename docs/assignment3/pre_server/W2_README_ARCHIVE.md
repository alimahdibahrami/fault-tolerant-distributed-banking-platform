# Assignment 3 — W2 delivery

**Status: `VERIFICATION_BLOCKED`.** Based directly on W1 commit `1db657c`; no bonuses and no remote publication.

Fresh W2 results: **288 automated tests**, **38 A1 reference tests**, and **8 real PostgreSQL groups** passed locally. One PostgreSQL group explicitly characterizes the remaining lack of global UUID uniqueness. Local results do **not** verify Kubernetes.

Docker 27.5.1, kubectl 1.33.1 and Minikube 1.36.0 were installed and attempted. Containerd/Docker failed because Unix socket creation is denied; Minikube, image build, E01–E07 and security enforcement remain blocked. See `evidence/w2/` for raw attempts and fresh results; W1 evidence is retained separately.

Start with [W2_FINAL_HANDOFF_FA.md](W2_FINAL_HANDOFF_FA.md), [runbook](docs/assignment3/RUNBOOK_FA.md), [technical report](docs/assignment3/TECHNICAL_REPORT_FA.pdf), [gate matrix](docs/assignment3/ACCEPTANCE_MATRIX.md), and [findings](docs/assignment3/W2_FINDINGS_FA.md).

On an isolated Ubuntu/WSL2 host with Docker already enabled:

```bash
bash scripts/assignment3/run_w2.sh
```

This installs isolated Python dependencies, checks actual daemon contact, builds/loads the image, deploys the dedicated `banking-a3` profile, owns its port-forward, runs acceptance and security, and exports one diagnostic ZIP. The successful live path has **not** run here. The blocked path and evidence export were executed. `--keep-running` retains the cluster for demo; ordinary completion stops the profile without deleting data.

Key W2 changes: startup recovery no longer blocks coordinator liveness; financial requests stay fenced during the initial sweep; startup errors release the journal lock; request-duration/readiness metrics; stronger receipt/2PC oracles; both-shard failover with prepared transactions and role samples; sustained financial load through HPA/rollout; guaranteed rollout cleanup; a security probe that cannot join the Gateway Service; immutable evidence paths; and publication guarded by live test results and exact image ID.

Use a fresh UUIDv4 per logical financial operation, and reuse it only for retries of the exact same request in the same domain. A central UUID registry across shards and Local/Coordinator is **not** implemented. Never reset balances, delete PVCs/journal, force-promote an uncertain primary, or treat PENDING/UNKNOWN as success.

The retained W1 handoff and historical A2 documents describe previous stages. Current results are the W2 report, matrix and evidence.
