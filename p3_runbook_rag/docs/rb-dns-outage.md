# Runbook: internal DNS resolution failing

## Symptoms
Users can reach sites by IP but not by name. Monitoring shows DNS query failures from the branch.

## Checks
From a client, query the branch resolver directly with `nslookup name 10.12.0.53`. If that fails, query the data center resolvers. If only the branch resolver fails, check that its forwarders are reachable on UDP and TCP port 53. Large responses (DNSSEC) need TCP 53 or EDNS0; a firewall that allows only UDP 53 breaks them.

## Fix
Restart the resolver service only after checking its logs. Point DHCP at the data center resolvers as a temporary measure, with a change record. Clear the client cache with `ipconfig /flushdns` after the fix.
