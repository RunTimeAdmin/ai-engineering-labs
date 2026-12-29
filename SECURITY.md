# Security

Please don't open a public issue for a security problem. Write to david@runtimeadmin.com with "ai-engineering-labs" in the subject. You'll get a reply within a week.

It helps to have the version or commit, the steps to reproduce it, what you saw, and what you think it lets someone do. If you found a live key or someone's personal data, say where it is and leave the value out.

## What to report

- A lab that changes something outside its own folder, or sends anything over the network with `LAB_FAKE=1` set.
- An API key that ends up in a file, a log or a prompt.
- A way past one of the approval gates or policy checks that works without editing the lab.

The attacks in the labs are there on purpose: the poisoned advisory, the instructions hidden in the FortiGate log, the red-team cases. They aren't vulnerabilities to report.

## Fixes

There are no releases. Fixes go into `main`. Please keep the details private until the fix is out. You'll be credited by the name you choose, or not at all if you'd prefer that.
