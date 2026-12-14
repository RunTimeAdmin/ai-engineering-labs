# Runbook: BGP session flapping to an ISP

## Symptoms
The neighbor state cycles between Established and Idle or Active. Syslog shows %BGP-5-ADJCHANGE messages every few minutes. Branch users report intermittent loss of internet reachability.

## First checks
Run `show ip bgp summary` and note the Up/Down timer and the number of flaps. Run `show interface` on the uplink and look for input errors, CRC errors and resets. A physical problem flaps the interface first; BGP follows.

## Common causes
Hold timer expiry from packet loss on the uplink. A maximum-prefix limit being exceeded: the router tears the session down when the peer sends more prefixes than allowed, and logs %BGP-3-MAXPFX. A changed or missing session password after maintenance, which logs TCP MD5 authentication failures.

## Fix
For max-prefix, confirm the peer's expected prefix count with the ISP before raising the limit. Never remove the limit to make the alarm stop. For authentication, confirm the key with the ISP over the phone, not over email. Escalate to the ISP NOC if the uplink shows errors you can't clear.
