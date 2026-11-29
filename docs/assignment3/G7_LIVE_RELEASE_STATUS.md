# G7 live verification and publication status

**Verification snapshot:** 2026-11-29. **Scope:** Assignment 3, designated single-node Minikube test environment, namespace `banking-a3`.

This document separates archived live acceptance from what can currently be reproduced from the Git repository alone.

## Recorded acceptance

| Test | Verified behavior | Recorded result |
| --- | --- | --- |
| E01 | Application Pod failure and replacement while financial operations remain consistent | PASS_LIVE |
| E02 | Primary PostgreSQL failover for both shards, including recovery of prepared/committed 2PC state | PASS_LIVE |
| E03 | Concurrent transaction workload checked against database balances and operation receipts | PASS_LIVE |
| E04 | Coordinator failures at three durable decision / acknowledgment boundaries | PASS_LIVE |
| E05 | CPU-driven HPA scale-out under recorded financial workload, followed by recovery toward baseline | PASS_LIVE |
| E06 | Rolling deployment and rollback under concurrent banking activity | PASS_LIVE |
| E07 | Repeated logical requests with transaction identity and conflict checking | PASS_LIVE |

Other recorded checks: **316 automated regressions passed**, **security allowed/denied probe PASS_LIVE**, **service metrics capture PASS_LIVE**, and **174 operations in the standardized G7 workload oracle**. These figures refer to the archived handoff, not to a fresh run of GitHub Actions.

## Evidence handling

The original verified G7/G9 archives contain detailed experiment JSON, independent financial oracles, operator/runtime outputs and verification manifests. They are preserved outside the public Git repository. Do not copy raw live evidence, credentials, transaction identifiers, kubeconfigs or database dumps into this repository without a deliberate privacy and provenance review.

The `docs/assignment3/ACCEPTANCE_MATRIX.*` and `TECHNICAL_REPORT_FA.*` files in the imported G9 source are older W2/pre-server snapshots. Their `BLOCKED_ENV` values **must not** be presented as current results; they are preserved only as historical artifacts until the separate final-report phase.

## Exact image provenance and release gate

The previously tested image ran inside Minikube. Image IDs recorded on the VPS host and inside the Minikube Docker runtime differed; this alone does not establish a byte-identical image transferable to a remote registry. The source contains `scripts/assignment3/release_proof.py` and `publish.sh`, which intentionally refuse to claim publication provenance without verified live image evidence and a matching application fingerprint.

A new image built on a GitHub-hosted runner can differ in base image, dependencies, layers or build environment. It **must not** inherit the label `G7-tested image` simply because its source commit passes CI. Before final acceptance: capture the immutable registry digest, verify runtime deployment, and rerun the appropriate banking and failure-safety checks on the published artifact.

## Explicit limitations

- The Minikube lab is single-node; permanent host/control-plane loss was not demonstrated.
- Multi-VM and disaster-recovery bonuses are not claimed.
- Offline CI cannot certify live PostgreSQL failover or 2PC recovery after process/node failure.
- The coordinator durable journal and PVC are not proof of a multi-replica coordinator deployment.
- Public GitHub and Docker Hub release links and immutable digests remain pending until their actual publication is independently checked.
