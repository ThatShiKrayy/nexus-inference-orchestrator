# Nexus Inference Orchestrator

A home-lab engineering project exploring resilient local AI inference across heterogeneous compute nodes.

## Scope

- HAProxy-based inference routing and backend health checks
- Failover and failback between Apple Silicon inference hosts
- Compute resource arbitration for competing AI workloads
- Infrastructure telemetry and evidence-based health reporting

## Implementation and engineering notes

- [Gateway configuration](gateway/haproxy.cfg)
- [Compute arbiter](arbiter/nexus-compute)
- [Architecture and recorded validation](docs/architecture-and-validation.md)
- [Compute lease lifecycle and limitations](docs/compute-lease-lifecycle.md)
- [Gateway Compose configuration](gateway/compose.yaml)
- [Inference telemetry engine](telemetry/inference-state.py)
- [Telemetry installation and integration](telemetry/README.md)
- [Declarative infrastructure intent](telemetry/infrastructure-intent.json)
- [Historical failover verification](telemetry/failover-verification.json)
- [Regression tests](telemetry/test_inference.py)

## Run the offline telemetry tests

```sh
cd telemetry
python3 -m unittest -v test_inference.py
```

The tests simulate observations and do not require live inference hosts. A fresh public GitHub checkout was tested by the maintainer on Fedora on December 8, 2026: all seven offline tests passed (reported runtime 0.001 s). See [test evidence](docs/offline-test-results.md). Replace documentation addresses before live use; keep generated databases and snapshots private.

The project explores backend redundancy, not a claim of complete end-to-end high availability. Gateway redundancy and additional failure scenarios remain areas for improvement.

## AI-assisted engineering

These projects use AI-assisted research, implementation, troubleshooting, and documentation. I direct the work, make architectural decisions, assess security implications, and validate changes against real infrastructure. AI-generated suggestions are not treated as evidence of correctness.

## Publication policy

This repository is being populated incrementally with sanitized, reviewed material. Planned entries are not yet published implementations. Credentials, private configuration, and sensitive operational data are excluded. Third-party code remains subject to its original licensing terms.

**Maintainer:** Scott Worley
