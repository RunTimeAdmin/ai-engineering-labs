# Runbook: DHCP scope exhausted

## Symptoms
New devices get 169.254.x.x addresses. The DHCP server reports the scope at 100 percent.

## Checks
Compare active leases with the number of expected devices. A sudden jump often means a rogue device, a looping switch port or a guest network sharing the scope. Look for one MAC address holding many leases.

## Fix
Shorten the lease time to 4 hours for guest scopes (8 days is the Windows default and far too long for guests). Enable DHCP snooping on access switches so only trusted ports can answer DHCP. Extend the scope only after you know why it filled.
