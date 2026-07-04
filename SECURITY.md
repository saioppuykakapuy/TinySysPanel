# Security Policy

TinySysPanel is designed for trusted local networks.

## Network Exposure

- The Windows PC Agent listens on port `5000` by default.
- Do not expose port `5000` directly to the public internet.
- Use TinySysPanel only on trusted LANs, VPNs, or isolated lab networks.
- Keep your Raspberry Pi and Windows PC updated.

## Sensitive Information

Do not share:

- Passwords or SSH keys.
- Public IP addresses.
- Private network diagrams that identify sensitive infrastructure.
- Logs that include secrets.

## Reporting Security Issues

Please do not open a public issue for sensitive security reports. Contact the maintainer privately, or create a minimal public issue saying that you have a security concern without posting exploit details.

When reporting, include:

- Affected version or commit.
- Steps to reproduce.
- Expected and actual impact.
- Suggested fix, if you have one.
