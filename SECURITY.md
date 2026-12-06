# Security and privacy

Report suspected vulnerabilities privately to the repository maintainer (GitHub private vulnerability reporting if enabled). Do not post exploit details, personal profiles or private keys in public issues.

RLT serves its dashboard and overlays on loopback port 8765 and reads RockSniffer's local API on port 9938. Do not expose these ports to other machines. Imported profiles, statistics, backups and settings are stored locally. Update checks contact GitHub; updates are checked against an Ed25519-signed manifest and SHA256 digest. This is not Windows Authenticode signing. The build process downloads dependencies from PyPI, GitHub and Microsoft. Source-mode historical import may install cryptography using pip with user approval. No telemetry service is implemented in the reviewed source.

The official release signing key is stored outside the repository in LOCALAPPDATA. Independent builders generate their own key; they cannot authenticate official updates with it. Never share the private key. Source availability alone does not prove a published binary was built from that source. Builds are not currently reproducible or independently attested.
