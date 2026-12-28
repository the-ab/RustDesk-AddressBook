# Community Address Book for RustDesk — release notes

## 0.6.11

- Apply the OpenSSH client security update for CVE-2026-60002 using signed Debian Trixie backports (openssh-client version 1:10.6p2-1~bpo13+1 or later).

## 0.6.10

- Apply the Debian shadow security update (CVE-2026-150246), requiring passwd version 1:4.17.5-0+deb13u1 or later.

## 0.6.9 – Performance improvements

Released on 2026-12-12.

- The device view loads 50 entries per page. Search, filters and sorting apply to all visible devices.
- The groups page counts devices in one query. SQLite imports look up RustDesk IDs in batches.
- Concurrent automatic hbbs checks share one run. Each status or update result is saved in a single transaction.
- Browsers cache versioned CSS and JavaScript files for longer. Gunicorn starts without a control socket in the read-only container.

## 0.6.8 – Debian security update

- Update Debian glibc to at least 2.41-12+deb13u6 (CVE-2026-136270). Existing architectures and signed update paths are unchanged.

## Community Address Book for RustDesk 0.6.7 – Multi-architecture security update

Release date: 2026-12-06.

- Publish one GHCR image tag for Linux AMD64, ARM64 and ARMv7 (armhf). Docker selects the image for the host automatically.
- Apply available Debian security updates, including OpenSSL 3.5.10, to every image. Update the cryptography wheel to 51.0.1 with OpenSSL 4.1.1 and Authlib to 1.9.11.
- Build missing ARMv7 Python extensions in a separate stage and keep the compiler and headers out of the runtime image.

## Community Address Book for RustDesk 0.6.6 – Security maintenance

Release date: 2026-11-27.

- Update the container to Python 3.13.18, apply the available Debian security updates, update Authlib to 1.9.10, and move to Gunicorn 27.0.1.
- Use the trusted client address consistently for rate limiting and authentication logs. Limit failed local reauthentication and account security checks.
- Require a fresh password confirmation for local 2FA and tie it to the current account security state. Protect existing 2FA enrollment when editing account security.

## Community Address Book for RustDesk 0.6.5 – Reauthentication continuation

Release date: 2026-10-25. Signed source packages and GHCR images (0.6.5/latest) are published.

- Automatically resume the originally selected RustDesk connection after successful reauthentication (issue #7), using an internal connection page and a regular link if the browser requires interaction.
- Resume interrupted device-password requests for the same device through the existing CSRF-protected POST and password modal.
- Preserve authentication freshness, local 2FA, OIDC identity binding, device permissions, session revocation and the existing Content Security Policy.

Use the normal signed update path from 0.6.3/0.6.4; from 0.6.2, prepare both updater files as described in the Admin Guide first. GHCR installations pull and recreate the selected image.

## Community Address Book for RustDesk 0.6.4 – Shell script permissions and documentation

Release date: 2026-10-02. Signed source packages and GHCR images (0.6.4/latest) are published.

- Store all five shipped shell scripts as executable in Git and both ZIP packages; restore execute bits explicitly after ZIP extraction.
- Add complete 0.6.3 and 0.6.4 entries to the English/German Web UI release history and align current installation/help/update examples.
- Allow installed 0.6.3 source installations to apply this signed 0.6.4 maintenance update normally; if the old updater lacks execute permission, start it with bash.

For an installed 0.6.3 with missing execute bits, run `bash scripts/update.sh /path/to/rustdesk-addressbook-update-flat-v0.6.4.zip`. The normal signature/SHA checks, persistence snapshot and rollback remain active. For an installed 0.6.2, follow the [one-time updater preparation](../../ADMIN-GUIDE.md#source-upgrade-from-062) first.

## Community Address Book for RustDesk 0.6.3 – Restore, import and update reliability

Local candidate dated 2026-10-02; its changes are included in release 0.6.4. No separate GitHub release or GHCR image was published for 0.6.3.

- Validate supported SQLite schemas, group references, user signatures and encrypted fields before restoring a database.
- Protect full restores with an exclusive maintenance lock and a durable rollback journal; recover interrupted restores at application startup and reload keys across web workers.
- Create unique backup filenames without overwriting existing backups.
- Query each RustDesk ID once per hbbs batch and update every device sharing that ID.
- Reject malformed CSV and ambiguous database/WAL/SHM ZIP filenames before import; complete batch queries before changing device status.
- Load settings once per request and invalidate the cache when settings change.
- Stop the service before snapshotting configured data/backup paths and all managed sources; roll back ZIP updates on build, start or health failure and report a health timeout as failure.
- Serialize updater invocations with flock and target only the configured container name.
- Update cryptography to 50.0.2, requests to 2.34.2, pytest to 9.1.1 and the Python container base to 3.13.15.
- Align English/German documentation, installation examples, Web UI help and release history with 0.6.3.

### Upgrade notes

Before the first source upgrade from 0.6.2, verify the signed new package and install both corrected updater files as described in the [Admin Guide](../../ADMIN-GUIDE.md#source-upgrade-from-062). The updater shipped in 0.6.2 does not provide the new complete rollback. Keep the pre-update backup.

After a full restore, sign in again. Restart the container if TLS certificates were restored. If concurrent requests prevent the exclusive restore lock, retry during a quiet period. GHCR installations use their published image update path.

## Community Address Book for RustDesk 0.6.2 – Recovery-code display and update-path reliability

Release date: 2026-08-14

- Fixed regenerated two-factor recovery codes not being displayed after the success message. Transient-secret expiry timestamps now restore explicit UTC timezone information after SQLite round-trips, so the one-time recovery-code payload can be consumed reliably.
- Fixed the source ZIP updater for managed Docker image names. Dotted names such as `rustdesk-addressbook-v0.6.1` are now recognized as project-managed and advanced to `rustdesk-addressbook-v0.6.2`; genuinely custom image names remain untouched.
- Fixed online update discovery in both the Web UI and `scripts/update.sh` so `latest.txt` accepts dotted release filenames such as `rustdesk-addressbook-update-flat-v0.6.2.zip`. The older compact filename form remains readable for backward compatibility.
- **One-time transition note:** an installed 0.6.1 instance cannot auto-discover 0.6.2 through `latest.txt` because the old online parser contains the defect fixed by this release. Copy the signed v0.6.2 triplet into `updates/` once and run `./scripts/update.sh`. The 0.6.1 signature verifier accepts the v0.6.2 package; dotted online discovery works normally afterwards.
- Included the current repository documentation layout under `docs/` and the repository safety validation for mandatory English/German documentation pairs. The updater removes the four obsolete root-level documents that were moved into `docs/`, preventing stale duplicates after an upgrade.
- Revalidated the complete source installer and flat-update package contents against the current `main` branch, including Docker build inputs, update verification files, scripts, templates, static assets, tests, and documentation.
- Kept the established Ed25519 update trust chain unchanged; release ZIPs are signed with the existing v1 release key and verified by the public key embedded in the package.
