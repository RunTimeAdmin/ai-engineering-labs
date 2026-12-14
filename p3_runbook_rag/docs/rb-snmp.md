# Standard: SNMP monitoring

Monitoring uses SNMPv3 with authentication and privacy (authPriv). SNMPv2c is allowed only read-only, only with a non-default community string, and only from the monitoring subnet 10.12.8.0/24 through an access list.

A read-write community is never allowed on any device. The community "public" is never allowed. If you find one, remove it and open a security ticket, because anyone who knows a read-write community can change the device's configuration.
