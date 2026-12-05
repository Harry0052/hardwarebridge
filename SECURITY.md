# Security

HardwareBridge is a local replay of a public sensor log. The demo is a static site. It does not take uploads, hold accounts, or ship credentials.

## Report a vulnerability

Open a private report through [GitHub security advisories](https://github.com/Harry0052/hardwarebridge/security/advisories/new) for this repository. Email is not a supported channel. Please include the version, the command you ran, and the effect you observed.

Do not send private sensor logs, packet captures from a network you do not administer, or secrets. The only log this project is set up to parse is the public Intel Lab file already in the tree.

## Scope

In scope: the C host mishandling its stdin records, the static page doing something other than reading its own JSON, and a dependency workflow that exposes the repository.

Out of scope: the physical security of Mica2Dot hardware, the historical Intel lab network, and availability of `db.csail.mit.edu` or the Internet Archive. Those hosts are upstream of the pinned file.

There is no bounty.
