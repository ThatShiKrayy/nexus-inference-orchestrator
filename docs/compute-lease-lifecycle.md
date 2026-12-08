# Compute lease lifecycle

## Source provenance

The gateway configuration and arbiter were extracted from the deployed host on December 8, 2026. Private addresses were replaced with RFC 5737 documentation addresses (primary 192.0.2.10, standby 192.0.2.20); the SSH account was replaced with operator. No intentional logic changes were made.

## Acquisition

The arbiter uses a nonblocking exclusive flock to serialize CLI invocations. It requires both backends UP, an idle standby, and an enabled primary Ollama launch agent without detected competing listeners. It records the lease, drains the primary, waits for zero active and queued sessions, and enters maintenance before verifying generation through the gateway on the standby. It then disables and unloads the primary launch agent and checks for remaining processes and conflicting listeners before marking the lease reserved.

## Release and recovery

Release requires a retained lease and checks for competing music listeners. It restores the primary launch agent while the primary remains in maintenance, checks model presence via /api/tags, returns the backend to ready, and waits for UP. If the latter wait fails, it returns the primary to maintenance. Successful release deletes the lease record. Errors retain an existing lease for explicit recovery. Recover invokes the same release procedure.

## Boundaries

- This is cooperative, single-host CLI coordination, not a distributed lock or enforcement against arbitrary direct clients.
- The lease has no expiration, owner authentication, or automatic rollback. Process termination or gateway restart can require explicit intervention.
- Atomic rename protects against partial replacement but is not a guarantee of durability across power loss.
- Listener checks are snapshots, limited to known ports, and do not prove all competing compute workloads are absent.
- Primary restoration tests model inventory and HTTP health, not successful primary generation.
- Gateway health checks use /api/tags. Only acquisition explicitly tests fallback generation and verifies its backend header.
- The gateway binds all interfaces; use trusted-network isolation and access controls. Do not expose this unauthenticated configuration to the Internet.
- The script assumes SSH key access, Docker access, socat inside the gateway container, and a specific macOS launch agent. Compose and launch-agent definitions are not yet published.
- Sanitized source has not been independently executed; adapt documentation addresses and identity before deployment.
