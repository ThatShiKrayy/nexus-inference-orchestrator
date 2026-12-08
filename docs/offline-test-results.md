# Offline regression test evidence

Date: 2026-12-08. Environment: Fedora. Source: maintainer-provided terminal output from a fresh clone of the public repository. Exact tested commit SHA and Python version were not captured.

Command from the telemetry directory: `python3 -m unittest -v test_inference.py`.

```text
test_cold (test_inference.Tests.test_cold) ... ok
test_failover (test_inference.Tests.test_failover) ... ok
test_gateway_failure (test_inference.Tests.test_gateway_failure) ... ok
test_ledger (test_inference.Tests.test_ledger) ... ok
test_missing (test_inference.Tests.test_missing) ... ok
test_residency_unknown (test_inference.Tests.test_residency_unknown) ... ok
test_unknown (test_inference.Tests.test_unknown) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.001s

OK
```

These offline tests exercise simulated observations and local ledger behavior. They do not establish live gateway availability, automatic outage detection, or compute-arbiter recovery correctness. No independent third-party test is claimed.
