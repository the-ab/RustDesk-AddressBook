from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

import app as app_module
from app import (
    _check_online_update_available,
    _csv_safe_cell,
    _online_update_manifest,
    _pop_transient_secret,
    _safe_extract_full_backup,
    _sign_user_security_state,
    _store_transient_secret,
)
from app.config import Config
from app.extensions import db
from app.models import Device, Group, TransientSecret, User
from tests.conftest import set_csrf


def test_health_and_security_headers(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert Config.APP_RELEASE_DATE == "2026-12-21"
    assert Path("VERSION").read_text(encoding="utf-8").strip() == "0.6.10"


def test_setup_requires_the_server_token(client, clean_app):
    csrf = set_csrf(client)
    response = client.post(
        "/setup",
        buffered=True,
        data={
            "csrf_token": csrf,
            "setup_token": "wrong-token",
            "username": "admin",
            "password": "correct-horse-battery-staple",
            "password2": "correct-horse-battery-staple",
        },
    )
    assert response.status_code == 200
    with clean_app.app_context():
        assert User.query.count() == 0

    csrf = set_csrf(client, "valid-setup-csrf")
    response = client.post(
        "/setup",
        buffered=True,
        data={
            "csrf_token": csrf,
            "setup_token": clean_app.config["SETUP_TOKEN"],
            "username": "admin",
            "password": "correct-horse-battery-staple",
            "password2": "correct-horse-battery-staple",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302
    with clean_app.app_context():
        admin = User.query.filter_by(username="admin").one()
        assert admin.is_admin
        assert admin.check_password("correct-horse-battery-staple")
        runtime_cfg = json.loads((Path(clean_app.config["DATA_DIR"]) / "config.json").read_text(encoding="utf-8"))
        assert "SETUP_TOKEN" not in runtime_cfg
        assert runtime_cfg["SETUP_COMPLETED"] is True
        assert clean_app.config["SETUP_TOKEN"] == ""


def test_transient_recovery_codes_survive_sqlite_datetime_roundtrip(clean_app):
    recovery_codes = ["ABCD-EFGH-IJKL", "MNOP-QRST-UVWX"]
    with clean_app.app_context():
        user = User(username="recovery-admin", role="admin", active=True, auth_provider="local")
        user.set_password("recovery-admin-password-123")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

        token = _store_transient_secret(user, "recovery_codes", recovery_codes, ttl_seconds=600)
        assert TransientSecret.query.filter_by(token=token).count() == 1

        db.session.remove()
        reloaded_user = db.session.get(User, user_id)
        assert reloaded_user is not None
        assert _pop_transient_secret(reloaded_user, token, "recovery_codes") == recovery_codes
        assert TransientSecret.query.filter_by(token=token).first() is None


def test_regular_user_group_visibility_and_admin_denial(client, clean_app):
    with clean_app.app_context():
        visible_group = Group(name="Visible", color="primary", icon="collection")
        hidden_group = Group(name="Hidden", color="secondary", icon="collection")
        db.session.add_all([visible_group, hidden_group])
        db.session.flush()
        db.session.add_all(
            [
                Device(name="Visible device", rustdesk_id="100", group=visible_group),
                Device(name="Hidden device", rustdesk_id="200", group=hidden_group),
                Device(name="Ungrouped device", rustdesk_id="300", group=None),
            ]
        )
        user = User(username="reader", role="user", active=True, auth_provider="local")
        user.set_password("reader-password-123")
        user.groups.append(visible_group)
        db.session.add(user)
        db.session.flush()
        _sign_user_security_state(user)
        db.session.commit()

    csrf = set_csrf(client)
    response = client.post(
        "/login",
        buffered=True,
        data={"csrf_token": csrf, "username": "reader", "password": "reader-password-123"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    devices = client.get("/devices")
    assert devices.status_code == 200
    assert b"Visible device" in devices.data
    assert b"Hidden device" not in devices.data
    assert b"Ungrouped device" not in devices.data
    assert client.get("/groups", buffered=True).status_code == 403


def test_restore_rejects_symbolic_links(clean_app, tmp_path):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w:gz") as tar:
        manifest = json.dumps({"format": "rustdesk-addressbook-full-backup", "version": 1}).encode()
        manifest_info = tarfile.TarInfo("manifest.json")
        manifest_info.size = len(manifest)
        tar.addfile(manifest_info, io.BytesIO(manifest))

        for name in ("data/addressbook.db", "data/config.json"):
            payload = b"placeholder"
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))

        link = tarfile.TarInfo("data/logs/escape")
        link.type = tarfile.SYMTYPE
        link.linkname = "/tmp"
        tar.addfile(link)

    with clean_app.app_context(), pytest.raises(ValueError, match="Nicht unterstützter Dateityp"):
        _safe_extract_full_backup(archive.getvalue(), tmp_path)


def test_github_release_update_default():
    assert Config.DEFAULT_UPDATE_BASE_URL == "https://github.com/the-ab/RustDesk-AddressBook/releases/latest/download"




def test_latest_manifest_selects_github_release_asset(clean_app, monkeypatch):
    monkeypatch.setitem(clean_app.config, "RAB_UPDATE_BASE_URL", Config.DEFAULT_UPDATE_BASE_URL)
    monkeypatch.setattr(
        app_module,
        "_fetch_text_url",
        lambda url, timeout=5.0: "rustdesk-addressbook-update-flat-v0.6.2.zip\n[en]\n- GitHub update source enabled.\n",
    )
    with clean_app.app_context():
        result = _online_update_manifest()
    assert result["ok"] is True
    assert result["file"] == "rustdesk-addressbook-update-flat-v0.6.2.zip"
    assert result["base_url"] == Config.DEFAULT_UPDATE_BASE_URL

def test_csv_formula_protection_and_disabled_online_updates(clean_app):
    assert _csv_safe_cell("=2+2").startswith("'")
    assert _csv_safe_cell("normal") == "normal"
    with clean_app.app_context():
        result = _check_online_update_available()
    assert result["disabled"] is True
    assert result["update_available"] is False


def test_administrator_pages_render(client, clean_app):
    with clean_app.app_context():
        admin = User(username="admin-pages", role="admin", active=True, auth_provider="local")
        admin.set_password("admin-pages-password-123")
        db.session.add(admin)
        db.session.flush()
        _sign_user_security_state(admin)
        db.session.commit()

    csrf = set_csrf(client)
    response = client.post(
        "/login",
        data={"csrf_token": csrf, "username": "admin-pages", "password": "admin-pages-password-123"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    for path in (
        "/",
        "/devices",
        "/groups",
        "/import",
        "/import/rustdesk-server",
        "/backup",
        "/security",
        "/settings",
        "/settings/oidc",
        "/users",
        "/account",
        "/help",
        "/release-notes",
    ):
        page = client.get(path)
        assert page.status_code == 200, path
        if path == "/":
            assert b"0.6.10" in page.data
            assert b"2026-12-21" in page.data


def test_ghcr_compose_bundle():
    compose = Path("docker-compose/compose.yaml").read_text(encoding="utf-8")
    env_example = Path("docker-compose/.env.example").read_text(encoding="utf-8")
    assert "ghcr.io/the-ab/rustdesk-addressbook:${RAB_IMAGE_TAG:-latest}" in compose
    assert "RAB_IMAGE_TAG=latest" in env_example
    assert Path("VERSION").read_text(encoding="utf-8").strip() in env_example


def test_docker_compose_env_documentation_and_login_footer(client, clean_app):
    english = Path("docker-compose/README.md").read_text(encoding="utf-8")
    german = Path("docker-compose/README.de.md").read_text(encoding="utf-8")
    for variable in (
        "RAB_IMAGE_TAG",
        "RAB_DATA_DIR",
        "APP_ENABLE_HTTPS",
        "RUSTDESK_SERVER_DB_HOST_PATH",
        "RAB_UPDATE_BASE_URL",
    ):
        assert variable in english
        assert variable in german

    # An empty database must retain the initial setup redirect.
    assert client.get("/login").status_code == 302
    with clean_app.app_context():
        user = User(username="footer-admin", role="admin")
        user.set_password("footer-test-password")
        db.session.add(user)
        db.session.commit()
    page = client.get("/login")
    assert page.status_code == 200
    assert b"app-footer-auth" in page.data
