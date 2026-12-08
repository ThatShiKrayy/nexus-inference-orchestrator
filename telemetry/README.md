# Inference state kit
Python 3 standard library only. No service changes, no inference generation, no root required if the collector account can access Docker and the LAN endpoints. Docker access is highly privileged; do not grant it solely for this kit without reviewing your existing permission model.

## Install and smoke test (Fedora)
Copy this telemetry directory into a private working directory, adapt the documentation IP addresses in infrastructure-intent.json, then:

```sh
cd telemetry
umask 077
chmod 700 .
python3 -m unittest -v test_inference.py
python3 inference-state.py --record-verification failover-verification.json
python3 inference-state.py --output inference-snapshot.json
python3 -m json.tool inference-snapshot.json
```

No runtime database is distributed in this repository. The historical verification JSON can initialize a new local ledger. The record command is idempotent. The engine polls HAProxy and both Ollama endpoints concurrently. Each run records changed classifications, not identical repeated samples. Output is atomically replaced and private by default. Failed probes are explicitly unknown or probe_failed, never silently healthy. `model_prerequisites_met` means the backend is eligible and required models are installed, not that generation was verified now. Warm/cold indicates any resident model, with actual names separately exposed. Routing is an expectation based on current backend eligibility, not attribution of an individual request. Docker socket access and endpoint connectivity must be verified on Fedora. Tests use simulated observations, not live servers.

## Integration
Keep the standalone snapshot private initially. The existing collector can import the module (or run the CLI) and merge a reviewed subset under `cluster.inference` before its existing atomic publication step. Do not independently rewrite the published snapshot, as that can race the collector. Keep the database and intent registry out of nginx's public tree. Review model names, sessions, timestamps and operational details before public exposure. The kit omits IPs and socket paths from its output. Nexus should consume the canonical assessment, explicitly distinguish historical verification from current probes, and not classify cold standby as failure. Existing collector source and service permissions have not been inspected, so no service integration or timer is installed. Polling installed models on every invocation is intentional for this initial version; caching may be added later. The event ledger has no retention policy yet; review growth before long-term scheduling.

## Inspect history
```sh
python3 - <<'PY'
import sqlite3
with sqlite3.connect('inference-events.sqlite3') as db:
    for row in db.execute('select at,kind,payload from events order by id desc limit 10'):
        print(*row, sep=' | ')
PY
```
