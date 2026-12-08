# 09 — Licensing, Security, and Responsible Use

## License review before reuse

For every dependency or copied source file:
1. Read the repository's current LICENSE file.
2. Identify licenses for subdirectories, UI bundles, generated assets, and vendored dependencies.
3. Check attribution, source-disclosure, network-use, patent, and redistribution obligations.
4. Keep a third-party notices file.
5. Ask qualified counsel for ambiguous commercial licensing questions.

Specific reminder: GADS has been described by its project materials as having a mixed license, including AGPL-3.0 components and a proprietary/obfuscated UI component. Confirm the current repository terms directly before use.

## Security baseline
- Require authentication for dashboard and API access.
- Apply role-based authorization to device and task operations.
- Do not expose ADB ports or device-control endpoints to the public internet.
- Use TLS for remote provider communication.
- Store credentials in a secret manager or protected environment, never in Git.
- Rotate tokens and scope them to the minimum required permissions.
- Keep audit logs for operator actions and device sessions.
- Restrict file transfer, shell access, and app installation to authorized roles.
- Patch host OS, ADB, automation drivers, and dependencies.
- Back up task metadata and configuration; test restores.

## Privacy baseline
- Use dedicated company-owned or explicitly authorized test devices.
- Use synthetic app accounts and non-production data.
- Mask secrets and personal information in screenshots/logs.
- Define retention periods for recordings, screenshots, and logs.
- Restrict who can view device streams and collected artifacts.

## Responsible-use boundary

Design this system for app QA, compatibility testing, accessibility checks, test automation, diagnostics, and device-lab management. Do not use it for fake views/followers, artificial likes/comments, ad-click manipulation, account farming, evading platform safeguards, or anti-detection.

## References
- GitHub licensing guide: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
- Android ADB: https://developer.android.com/tools/adb
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
