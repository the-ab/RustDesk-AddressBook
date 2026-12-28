# Community Address Book for RustDesk — security status, release 0.6.11

**Date:** 2026-12-28

**Version:** `0.6.11-openssh-security` (release 0.6.11)

## 0.6.11

- Apply the OpenSSH client security update for CVE-2026-60002 using signed Debian Trixie backports (openssh-client version 1:10.6p2-1~bpo13+1 or later).

## 0.6.10

- Apply the Debian shadow security update (CVE-2026-150246), requiring passwd version 1:4.17.5-0+deb13u1 or later.

## 0.6.9 – Device view

The application applies group permissions when counting and selecting devices before pagination.

## 0.6.8 – Debian security update

- Update Debian glibc to at least 2.41-12+deb13u6 (CVE-2026-136270). Existing architectures and signed update paths are unchanged.

## Changes in 0.6.7

- Publish one GHCR image tag for Linux AMD64, ARM64 and ARMv7 (armhf). Docker selects the image for the host automatically.
- Apply available Debian security updates, including OpenSSL 3.5.10, to every image. Update the cryptography wheel to 51.0.1 with OpenSSL 4.1.1 and Authlib to 1.9.11.
- Build missing ARMv7 Python extensions in a separate stage and keep the compiler and headers out of the runtime image.

## Changes in 0.6.6

- Update the container to Python 3.13.18, apply the available Debian security updates, update Authlib to 1.9.10, and move to Gunicorn 27.0.1.
- Use the trusted client address consistently for rate limiting and authentication logs. Limit failed local reauthentication and account security checks.
- Require a fresh password confirmation for local 2FA and tie it to the current account security state. Protect existing 2FA enrollment when editing account security.

## Changes in 0.6.5

- Automatically resume the originally selected RustDesk connection after successful reauthentication (issue #7), using an internal connection page and a regular link if the browser requires interaction.
- Resume interrupted device-password requests for the same device through the existing CSRF-protected POST and password modal.
- Preserve authentication freshness, local 2FA, OIDC identity binding, device permissions, session revocation and the existing Content Security Policy.

## Changes in 0.6.3 and 0.6.4

- Store all five shipped shell scripts as executable in Git and both ZIP packages; restore execute bits explicitly after ZIP extraction.
- Validate supported SQLite schemas, group references, user signatures and encrypted fields before restoring a database.
- Protect full restores with an exclusive maintenance lock and a durable rollback journal; recover interrupted restores at application startup and reload keys across web workers.
- Create unique backup filenames without overwriting existing backups.
- Reject malformed CSV and ambiguous database/WAL/SHM ZIP filenames before import; complete batch queries before changing device status.
- Stop the service before snapshotting configured data/backup paths and all managed sources; roll back ZIP updates on build, start or health failure and report a health timeout as failure.
- Serialize updater invocations with flock and target only the configured container name.
- Update cryptography to 50.0.2, requests to 2.34.2, pytest to 9.1.1 and the Python container base to 3.13.15.

The existing signed-update trust key is unchanged. Startup recovery, restore locking, schema/key validation and updater rollback are covered by local regression tests; a real Docker upgrade from signed 0.6.2 preserved the administrator, encrypted device data and configuration. This is a technical review, not a complete production or security acceptance. Follow the [Admin Guide](../../ADMIN-GUIDE.md#source-upgrade-from-062) before upgrading an installed 0.6.2 updater.

> English is the default documentation language. The German edition is available as [`SECURITY-REPORT.de.md`](SECURITY-REPORT.de.md).

## Addressed security areas

- Update packages are verified before extraction using Ed25519 and a signed SHA-256 checksum.
- Full-backup restore accepts only regular files in approved paths and limits member count, individual file size, and total extracted size.
- Existing 0.5.26 user signatures are migrated only after successful validation of the old signature format. From 0.5.27 onward, signatures also cover group assignments and session state.
- Security-relevant account changes revoke existing sessions.
- OIDC identities are bound only by issuer and `sub`; domain filters require `email_verified=true`.
- Initial setup requires a server-generated setup token.
- Password retrieval, RustDesk connection start, and password CSV export require recent authentication and are audited.
- SSH import requires a previously verified SHA-256 host-key fingerprint and uses `StrictHostKeyChecking=yes`.
- CSV formula injection, stored icon DOM injection, unlimited authentication-event growth, and external JavaScript dependencies have been addressed.
- The main container runs as an unprivileged user with dropped capabilities, `no-new-privileges`, a read-only root filesystem, and a limited tmpfs.
- Python dependencies and the Python base image are pinned to explicit versions.

## Intentionally retained operating options

- HTTP can still be enabled explicitly, but remains disabled by default. HTTPS is required for production access.
- Private OIDC issuers remain possible but must be explicitly allowed with `OIDC_ALLOW_PRIVATE_ISSUER=true`.
- Unsigned local updates are available only as an explicit interactive emergency path through `RAB_ALLOW_UNSIGNED_LOCAL_UPDATES=true`; automated unsigned updates remain blocked.
- The SQLite database is not fully encrypted. Device passwords and the OIDC client secret are encrypted field by field. Protect and back up `data/config.json` accordingly.

## Migration note

The old 0.5.26 signature format did not include group assignments. During the one-time upgrade, existing assignments are accepted only after the old user identity has been validated and are then protected by the new signature format. Direct changes to roles, identity, session state, or group assignments are detected after migration and block login or the active session.

## Container runtime and health

The web process remains unprivileged. A separate profiled init service receives only the capabilities required to prepare persistent directory permissions and is invoked as `docker compose run --rm`, so Docker removes it immediately after completion. The health check verifies the listener and SQLite connection. The base image uses Debian Trixie.

## Documentation language layout

Standard Markdown files are English and German editions use the `*.de.md` suffix. The README, Admin Guide, Web UI help and release notes describe 0.6.7; historical release entries and published GHCR image examples retain their original version. Existing signed-update verification, authorization boundaries, setup-token cleanup, repository safety checks, and the local test suite remain in place.

## Public repository note

The repository is prepared for public source publication, but production data, `.env` files, databases, backups, logs, TLS private keys, and private release-signing keys must never be committed. Run `python scripts/check_repository_safety.py` before every initial or release push. Security reports should follow [`../../SECURITY.md`](../../SECURITY.md) and must not be opened publicly before coordinated remediation.
