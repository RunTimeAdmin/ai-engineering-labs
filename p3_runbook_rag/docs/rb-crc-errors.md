# Runbook: rising CRC and input errors on a link

## Symptoms
`show interface` shows input errors and CRC counters increasing. Users report slow transfers.

## Causes
CRC errors are almost always physical: a bad cable, a dirty or damaged fiber connector, a failing optic, or electrical interference. A duplex mismatch shows late collisions on the half-duplex side instead.

## Fix
Clear the counters with `clear counters`, wait five minutes, and check again so you know the errors are current. Check optic light levels with `show interface transceiver`. Swap the patch cable first, then the optic. Record what you replaced in the ticket.
