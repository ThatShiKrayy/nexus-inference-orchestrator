# Nexus Inference Orchestrator

A home-lab engineering project exploring resilient local AI inference across heterogeneous compute nodes.

## Scope

- HAProxy-based inference routing and backend health checks
- Failover and failback between Apple Silicon inference hosts
- Compute resource arbitration for competing AI workloads
- Infrastructure telemetry and evidence-based health reporting

## Planned engineering notes

- Inference availability and failover validation
- Exclusive compute leases and fallback verification
- Accurate reporting of model availability and backend state

The project explores backend redundancy, not a claim of complete end-to-end high availability. Gateway redundancy and additional failure scenarios remain areas for improvement.

## AI-assisted engineering

These projects use AI-assisted research, implementation, troubleshooting, and documentation. I direct the work, make architectural decisions, assess security implications, and validate changes against real infrastructure. AI-generated suggestions are not treated as evidence of correctness.

## Publication policy

This repository is being populated incrementally with sanitized, reviewed material. Planned entries are not yet published implementations. Credentials, private configuration, and sensitive operational data are excluded. Third-party code remains subject to its original licensing terms.

**Maintainer:** Scott Worley
