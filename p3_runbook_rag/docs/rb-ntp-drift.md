# Runbook: clock drift and NTP

## Symptoms
Logs from different devices don't line up during an investigation. Certificate validation fails with "not yet valid". Kerberos logins fail when clocks differ by more than five minutes.

## Checks
`show ntp status` should show the clock as synchronized with a stratum below 16. Stratum 16 means unsynchronized.

## Fix
Use at least three internal NTP servers so a single bad source can be outvoted. Allow UDP 123 to them. A change to the NTP server list is a security-relevant change: record it in a ticket.
