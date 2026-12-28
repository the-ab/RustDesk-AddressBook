# Community-Adressbuch für RustDesk – Releasehistorie

## 0.6.11

- OpenSSH-Client-Sicherheitsupdate für CVE-2026-60002 aus signierten Debian-Trixie-Backports einspielen (openssh-client ab 1:10.6p2-1~bpo13+1).

## 0.6.10

- Debian-Sicherheitsupdate für shadow einspielen (CVE-2026-150246); erforderlich ist passwd ab 1:4.17.5-0+deb13u1.

## 0.6.9 – Leistungsverbesserungen

Veröffentlicht am 12.12.2026.

- Die Geräteansicht lädt 50 Einträge pro Seite. Suche, Filter und Sortierung gelten für alle sichtbaren Geräte.
- Die Gruppenübersicht zählt Geräte in einer gemeinsamen Abfrage. Der SQLite-Import gleicht RustDesk-IDs blockweise ab.
- Parallele automatische hbbs-Abfragen teilen sich einen Prüflauf. Status- und Updateergebnisse werden jeweils in einer Transaktion gespeichert.
- Browser speichern versionierte CSS- und JavaScript-Dateien länger. Gunicorn startet im schreibgeschützten Container ohne Steuer-Socket.

## 0.6.8 – Debian-Sicherheitsupdate

- Debian-glibc mindestens auf 2.41-12+deb13u6 aktualisieren (CVE-2026-136270). Die bisherigen Architekturen und signierten Update-Wege bleiben erhalten.

## Community-Adressbuch für RustDesk 0.6.7 – Sicherheitsupdate für AMD64 und ARM

Release-Datum: 06.12.2026.

- Ein gemeinsames GHCR-Tag für Linux AMD64, ARM64 und ARMv7 (armhf) veröffentlichen. Docker wählt das passende Image automatisch.
- Verfügbare Debian-Sicherheitsupdates einschließlich OpenSSL 3.5.10 in allen Images einspielen. Das cryptography-Wheel auf 51.0.1 mit OpenSSL 4.1.1 und Authlib auf 1.9.11 aktualisieren.
- Fehlende Python-Erweiterungen für ARMv7 in einer eigenen Buildstufe erstellen. Compiler und Header bleiben außerhalb des Laufzeitimages.

## Community-Adressbuch für RustDesk 0.6.6 – Sicherheitsupdate

Release-Datum: 27.11.2026.

- Container auf Python 3.13.18 aktualisieren, verfügbare Debian-Sicherheitsupdates übernehmen, Authlib auf 1.9.10 und Gunicorn auf 27.0.1 aktualisieren.
- Für Anmeldesperre und Authentifizierungsprotokoll dieselbe vertrauenswürdige Client-IP verwenden. Fehlversuche bei lokalen Nachanmeldungen und Sicherheitsprüfungen am Konto begrenzen.
- Für lokale 2FA eine frische Passwortbestätigung verlangen und an den aktuellen Sicherheitsstand des Kontos binden. Bestehende 2FA bei Änderungen am Konto schützen.

## Community-Adressbuch für RustDesk 0.6.5 – Fortsetzung nach erneuter Anmeldung

Release-Datum: 25.10.2026. Signierte Quellpakete und GHCR-Images (0.6.5/latest) sind veröffentlicht.

- Nach erfolgreicher erneuter Anmeldung automatisch die ursprünglich gewählte RustDesk-Verbindung fortsetzen (Issue #7), über eine interne Verbindungsseite mit regulärem Link bei erforderlicher Browserinteraktion.
- Unterbrochene Gerätepasswort-Abfragen für dasselbe Gerät über den bestehenden CSRF-geschützten POST und das Passwortfenster fortsetzen.
- Authentifizierungsfenster, lokale 2FA, OIDC-Kontobindung, Geräteberechtigungen, Sitzungswiderruf und bestehende Content Security Policy erhalten.

Von 0.6.3/0.6.4 den regulären signierten Updateweg verwenden; von 0.6.2 zuerst beide Updater-Dateien gemäß Administratorhandbuch vorbereiten. GHCR-Installationen holen das gewählte Image und erstellen den Container neu.

## Community-Adressbuch für RustDesk 0.6.4 – Skriptrechte und Dokumentation

Release-Datum: 02.10.2026. Signierte Quellpakete und GHCR-Images (0.6.4/latest) sind veröffentlicht.

- Alle fünf mitgelieferten Shellskripte in Git und beiden ZIP-Paketen ausführbar speichern; Ausführungsrechte nach dem Entpacken ausdrücklich wiederherstellen.
- Vollständige 0.6.3- und 0.6.4-Einträge in der englischen/deutschen WebUI-Releasehistorie ergänzen und aktuelle Installations-/Hilfe-/Updatebeispiele abstimmen.
- Bestehende Quellinstallationen mit 0.6.3 können dieses signierte Wartungsupdate 0.6.4 regulär installieren; fehlt dem alten Updater das Ausführungsrecht, mit bash starten.

Bei installierter 0.6.3 mit fehlenden Ausführungsrechten `bash scripts/update.sh /pfad/rustdesk-addressbook-update-flat-v0.6.4.zip` starten. Reguläre Signatur-/SHA-Prüfung, Persistenzsicherung und Rückweg bleiben aktiv. Bei installierter 0.6.2 zuerst die [einmalige Updater-Vorbereitung](../../ADMIN-GUIDE.de.md#quellcode-upgrade-von-062) durchführen.

## Community-Adressbuch für RustDesk 0.6.3 – Zuverlässiger Restore, Import und Updatepfad

Lokaler Kandidat vom 02.10.2026; seine Änderungen sind in Release 0.6.4 enthalten. Für 0.6.3 wurde kein gesondertes GitHub-Release oder GHCR-Image veröffentlicht.

- Unterstütztes SQLite-Schema, Gruppenzuordnungen, Benutzersignaturen und verschlüsselte Felder vor dem Datenbank-Restore prüfen.
- Vollrestores durch exklusive Wartungssperre und dauerhaftes Rückwegjournal schützen; unterbrochene Restores beim Anwendungsstart wiederherstellen und Schlüssel in allen Webprozessen neu laden.
- Eindeutige Backupnamen erzeugen, ohne vorhandene Backups zu überschreiben.
- Jede RustDesk-ID pro hbbs-Stapel nur einmal abfragen und alle Geräte mit derselben ID aktualisieren.
- Fehlerhafte CSV und mehrdeutige Datenbank-/WAL-/SHM-ZIP-Namen vor dem Import abweisen; Stapelabfragen vor der Änderung des Gerätestatus vollständig abschließen.
- Einstellungen einmal pro Anfrage laden und den Cache bei Änderungen verwerfen.
- Dienst vor der Sicherung konfigurierter Daten-/Backuppfade und sämtlicher verwalteter Quellen stoppen; ZIP-Updates bei Build-, Start- oder Health-Fehlern zurückrollen und einen Health-Timeout als Fehler melden.
- Gleichzeitige Updater-Aufrufe mit flock sperren und ausschließlich den konfigurierten Containernamen verwenden.
- cryptography auf 50.0.2, requests auf 2.34.2, pytest auf 9.1.1 und die Python-Containerbasis auf 3.13.15 aktualisieren.
- Englische/deutsche Dokumentation, Installationsbeispiele, WebUI-Hilfe und Änderungshistorie auf 0.6.3 abstimmen.

### Hinweise zum Wechsel

Vor dem ersten Quellcode-Upgrade von 0.6.2 das signierte neue Paket prüfen und beide korrigierten Updater-Dateien gemäß [Administratorhandbuch](../../ADMIN-GUIDE.de.md#quellcode-upgrade-von-062) übernehmen. Der in 0.6.2 enthaltene Updater bietet den neuen vollständigen Rückweg noch nicht. Pre-Update-Sicherung behalten.

Nach einem Vollrestore erneut anmelden. Wurden TLS-Zertifikate wiederhergestellt, den Container neu starten. Verhindern parallele Anfragen die exklusive Restore-Sperre, den Restore in einer ruhigen Phase erneut versuchen. GHCR-Installationen verwenden ihren veröffentlichten Image-Updatepfad.

## Community-Adressbuch für RustDesk 0.6.2 – Anzeige der Wiederherstellungscodes und zuverlässiger Updatepfad

Release-Datum: 2026-08-14

- Behoben: Nach dem Neuerstellen von Zwei-Faktor-Wiederherstellungscodes wurden die Codes trotz Erfolgsmeldung nicht angezeigt. Ablaufzeitstempel kurzlebiger Secrets erhalten nach SQLite-Roundtrips wieder eindeutig die UTC-Zeitzone, sodass die einmalige Code-Ausgabe zuverlässig funktioniert.
- Behoben: Der Quellcode-ZIP-Updater erkennt verwaltete punktierte Docker-Image-Namen wieder korrekt. Namen wie `rustdesk-addressbook-v0.6.1` werden auf `rustdesk-addressbook-v0.6.2` weitergeführt; tatsächlich benutzerdefinierte Image-Namen bleiben unverändert.
- Behoben: WebUI und `scripts/update.sh` erkennen in `latest.txt` wieder punktierte Release-Dateinamen wie `rustdesk-addressbook-update-flat-v0.6.2.zip`. Das ältere kompakte Namensformat bleibt für vorhandene Installationen rückwärtskompatibel lesbar.
- **Einmaliger Übergangshinweis:** Eine laufende 0.6.1-Installation kann v0.6.2 wegen des alten Online-Parsers nicht automatisch über `latest.txt` entdecken. Das signierte v0.6.2-Triplett daher einmal lokal nach `updates/` kopieren und `./scripts/update.sh` ausführen. Die Signaturprüfung von 0.6.1 akzeptiert das v0.6.2-Paket; nach dem Update funktioniert die punktierte Online-Erkennung wieder.
- Die aktuelle Repository-Dokumentationsstruktur unter `docs/` sowie die Sicherheitsprüfung verpflichtender englischer/deutscher Dokumentationspaare sind Bestandteil dieses Releases. Beim Update werden die vier nach `docs/` verschobenen alten Stammdateien gezielt entfernt, damit keine veralteten Duplikate zurückbleiben.
- Der vollständige Inhalt von Quellcode-Installer und Flat-Update-Paket wurde gegen den aktuellen `main`-Stand geprüft, einschließlich Docker-Builddateien, Update-Verifikation, Skripten, Templates, statischen Dateien, Tests und Dokumentation.
- Die bestehende Ed25519-Vertrauenskette für Updates bleibt unverändert; die Release-ZIPs werden mit dem vorhandenen v1-Release-Schlüssel signiert und mit dem im Paket enthaltenen öffentlichen Schlüssel geprüft.
