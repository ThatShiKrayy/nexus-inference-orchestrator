# Architecture and recorded validation

NIO coordinates local inference routing and exclusive compute reservations across Apple Silicon hosts, using a Fedora-based HAProxy gateway.

```mermaid
flowchart LR
  Clients --> LB[HAProxy gateway]
  LB --> Primary[M1 Max / Ollama]
  LB -. standby .-> Backup[M4 / Ollama]
  Arbiter[Compute arbiter] --> LB
  Arbiter --> Primary
  Observability[Runtime evidence] -.-> LB
```

## Recorded December 5, 2026 tests

| Backend | Model | Generation rate | Total request duration |
| --- | --- | ---: | ---: |
| M1 Max, warm primary | qwen3.5:9b | 47.39 tok/s | 3.616 s |
| M4, cold standby | qwen3.5:9b | 28.33 tok/s | 13.735 s |

These are individual historical measurements, not statistical benchmarks. The recorded standby model load duration was 5.031 s. Controlled failover and failback were verified; autonomous failure detection was not independently established by this test. Earlier configurations had the standby disabled; those observations are not evidence of successful failover.

## Compute reservation lifecycle

The recorded acquire operation progressed through draining, verifying_fallback, isolating, and reserved. Fallback generation was verified before exclusive access was granted. The primary was reported in maintenance and the standby UP. Release progressed through recovering and released, returning both backends to UP with no active lease. A release without a managed lease was rejected.

The reservation was exercised for a local music production workload. The [sanitized arbiter](../arbiter/nexus-compute) is published; raw test evidence is pending review.

## Limitations

- The HAProxy gateway is a single point of failure.
- Cold model loading increases standby latency.
- Controlled failover does not establish recovery from every unplanned failure.
- A backend health check alone is not proof of successful generation.
- Crash recovery, concurrent lease requests and failure during restoration require explicit validation before stronger reliability claims can be made.

## Provenance

This document summarizes historical troubleshooting and test records. The sanitized [gateway configuration](../gateway/haproxy.cfg) and [arbiter](../arbiter/nexus-compute) are published; raw logs and remaining deployment components are pending. AI assisted engineering and documentation; the maintainer directed and validated the deployed work.
