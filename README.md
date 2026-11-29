# Fault-Tolerant Distributed Banking Platform

**Assignment 3 - Distributed Systems | Kubernetes-based distributed banking**

This repository continues the two-shard banking platform from Assignment 2 and adds Kubernetes orchestration, replicated PostgreSQL clusters, service recovery, autoscaling, controlled updates, and evidence-driven financial correctness checks.

## Verification status

| Scope | Recorded status | Meaning |
| --- | --- | --- |
| G7 live acceptance, E01-E07 | **7/7 PASS_LIVE** | Verified on the designated single-node Minikube lab; archived evidence is retained separately. |
| Regression suite | **316 passed** | Result recorded in the verified G9 handoff; CI must independently rerun it. |
| Security and service metrics | **PASS_LIVE** | NetworkPolicy allowed/denied probes and four service metric scrapes were checked in G7. |
| Public GitHub release | **In progress** | Do not interpret this README as proof of a completed publication. |
| Docker Hub image | **NOT YET VERIFIED** | No published digest or registry-to-G7 image equivalence is claimed. |
| Multi-VM / permanent node loss bonuses | **Not demonstrated** | This lab runs on a single Minikube node. |

These results apply to the **G7/G9 verified source and live environment**, not automatically to an image rebuilt later by GitHub Actions. The original live evidence is not included in this repository's Git history. See [G7 verification and release status](docs/assignment3/G7_LIVE_RELEASE_STATUS.md).

## Architecture

```mermaid
flowchart TD
    C[Banking client] --> G[Kubernetes NodePort and Gateway Service]
    G --> GA[Gateway Deployment]
    GA --> SA[Shard A Service]
    GA --> SB[Shard B Service]
    GA --> CO[Coordinator Service]
    CO --> SA
    CO --> SB
    SA --> A[Shard A app Pods]
    SB --> B[Shard B app Pods]
    A --> DA[(PostgreSQL A: primary and standby)]
    B --> DB[(PostgreSQL B: primary and standby)]
    CO --> J[(Durable 2PC journal PVC)]
```

- **Shard A** owns accounts `A0001` through `A1000`; **Shard B** owns `A1001` through `A2000`.
- The Gateway selects the logical shard; Kubernetes Services distribute requests to healthy application Pods.
- Each shard uses a CloudNativePG-managed PostgreSQL primary/standby pair with persistent storage.
- Cross-shard transfers use durable two-phase commit (2PC), PostgreSQL prepared transactions, and retry-safe transaction identifiers.
- The Coordinator journal is persistent; it is not a multi-node HA coordinator.

## Repository map

| Path | Purpose |
| --- | --- |
| `bank_platform/` | Gateway, shard services, coordinator, banking and transaction logic |
| `k8s/banking.yaml` | Kubernetes deployments, services, configuration, HPA, network policy, storage integration |
| `k8s/vendor/` | Pinned CloudNativePG operator manifests and checksum |
| `config/`, `database/` | Shard mappings and database initialization |
| `scripts/assignment3/` | Preflight, deployment, experiment runner, evidence collection, verification |
| `tests/` | Automated regression and fault-contract checks |
| `docs/assignment3/` | Architecture, safety guidance, runbook and historical reports |
| `.github/workflows/` | Offline CI; registry publishing is managed separately after provenance review |

## Reproducible offline checks

Use Python 3.12 and a fresh virtual environment on a development machine:

```bash
python -m pip install -r requirements-assignment3.txt -c constraints-runtime.txt
python -m pytest tests -q
python scripts/assignment3/validate_manifests.py
sha256sum -c k8s/vendor/SHA256SUMS
```

These checks are **not** a substitute for live Kubernetes acceptance or database-failover tests.

## Dedicated Kubernetes test environment

The included scripts target an isolated Minikube lab with a scoped Kubernetes context and namespace. Read the [first-run guide](docs/assignment3/SERVER_FIRST_RUN_FA.md), [runbook](docs/assignment3/RUNBOOK_FA.md), and [fault-testing guidance](docs/assignment3/pre_server/FAILURE_ORACLES_FA.md) before running disruptive tests. Never aim destructive experiments at production banking data or unrelated Kubernetes resources.

For an initial non-destructive host check on a dedicated Ubuntu test machine:

```bash
bash scripts/assignment3/host_preflight.sh
```

Do not execute a full disruptive experiment suite without reviewing its preconditions, backup state and exact Kubernetes target.

## Release and evidence discipline

1. Review source, configuration, secret exposure and all Git history before making the repository public.
2. Run GitHub Actions offline CI and verify the exact commit SHA.
3. Build and publish a commit-tagged image via an explicitly authorized workflow.
4. Record the Docker Hub repository digest and validate the **published artifact** against the application and banking invariants. A rebuilt image is not automatically identical to the G7-tested image.
5. Record verified image references and release links in the final university report.

Historical W1/W2 and pre-server documents remain in `docs/` for traceability. Their `BLOCKED_ENV` or `LIVE_VERIFICATION_PENDING` entries describe **earlier stages** and are not current G7 acceptance results. The draft `TECHNICAL_REPORT_FA` is not the finalized Assignment 3 report.

## Security and scope

Never commit real `.env` files, tokens, kubeconfigs, database dumps, operational journals or raw experiment evidence containing sensitive identifiers. The included `.env.example` is a placeholder template only. Single-node Minikube, database HA within that node, and durable 2PC recovery are distinct from surviving permanent loss of the VM or control plane.
