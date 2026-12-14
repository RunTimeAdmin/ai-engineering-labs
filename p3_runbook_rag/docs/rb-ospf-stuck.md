# Runbook: OSPF adjacency stuck in EXSTART or EXCHANGE

## Symptoms
`show ip ospf neighbor` shows the neighbor stuck in EXSTART or EXCHANGE and never reaching FULL. Routes from that area are missing.

## Cause
In almost every case this is an MTU mismatch between the two interfaces. Database description packets larger than the smaller MTU are dropped, so the exchange never finishes.

## Fix
Compare `show interface` MTU on both ends and set them equal. As a temporary workaround only, `ip ospf mtu-ignore` lets the adjacency form, but it hides the real problem and large packets will still be dropped. Other checks if the MTU matches: duplicate router IDs, and area type mismatch (stub flags must agree).
