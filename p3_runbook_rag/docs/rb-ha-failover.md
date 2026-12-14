# Runbook: unexpected firewall HA failover

## Symptoms
The FortiGate cluster changes primary. Sessions drop for a few seconds. The event log shows an HA state change.

## Checks
Run `get system ha status` to see which unit is primary and why. Monitored interface failure is the most common trigger: a monitored port went down on the primary. A heartbeat failure (both units become primary, called split brain) is the worst case.

## Fix
For split brain, check the heartbeat links first; use two heartbeat interfaces on separate cables. Do not run debug overrides on a production cluster outside a change window. After any failover, confirm session sync status and that both units run the same firmware.
