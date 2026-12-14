# Runbook: site-to-site IPsec tunnel down

## Symptoms
The branch loses access to data center applications. The tunnel shows down in the firewall's VPN monitor. Phase 1 or phase 2 negotiation errors appear in the event log.

## Phase 1 failures
Check that the peer's public IP has not changed, that the pre-shared key matches, and that both sides propose the same IKE version, encryption, hash and Diffie-Hellman group. A proposal mismatch logs "no matching proposal".

## Phase 2 failures
Phase 2 fails when the proxy IDs (local and remote subnets, called selectors on FortiGate) don't match exactly on both ends. A /24 on one side and a /16 on the other will not negotiate.

## Fix and verify
Correct the mismatch on the side that changed most recently. Bring the tunnel up with traffic, not only with the "bring up" button, and confirm with a ping from a host behind each side. Check that dead peer detection is enabled on both ends so a failure is detected within about a minute.
