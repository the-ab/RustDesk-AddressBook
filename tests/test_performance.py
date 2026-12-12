from __future__ import annotations

import fcntl
import re
import sqlite3
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import event

import app as application
from app.extensions import db
from app.models import Device, Group, ImportBlocklistEntry, User
from tests.conftest import set_csrf


def login(client, role="admin", groups=()):
    user = User(username="page-test", role=role, active=True, auth_provider="local", groups=list(groups))
    user.set_password("test-only-password")
    db.session.add(user)
    db.session.flush()
    application._sign_user_security_state(user)
    db.session.commit()
    response = client.post(
        "/login",
        data={"csrf_token": set_csrf(client), "username": user.username, "password": "test-only-password"},
        buffered=True,
    )
    assert response.status_code == 302 and response.location == "/"


def test_device_pages_preserve_visibility_filters_and_ties(client, clean_app):
    with clean_app.app_context():
        visible, hidden = Group(name="Visible"), Group(name="Hidden")
        db.session.add_all([visible, hidden])
        db.session.flush()
        for i in range(52):
            db.session.add(Device(name="Same", group=visible, rustdesk_id=str(i), os="Linux", favorite=True))
        db.session.add_all([
            Device(name="Same", group=hidden, rustdesk_id="hidden", os="Private OS", favorite=True),
            Device(name="Same", rustdesk_id="ungrouped", os="Private OS", favorite=True),
            Device(name="Different", group=visible, rustdesk_id="other", os="Windows"),
        ])
        group_id = visible.id
        login(client, "user", [visible])

    query = {"group": str(group_id), "q": "Same", "os": "Linux", "fav": "1", "sort": "name", "view": "cards"}
    page = client.get("/devices", query_string=query).text
    assert "1–50 von 52" in page and "Private OS" not in page
    assert re.findall(r"<code>([0-9]+)</code>", page) == [str(i) for i in range(50)]
    next_url = unescape(re.search(r'href="([^"]+)" aria-label="Nächste Seite"', page).group(1))
    assert parse_qs(urlsplit(next_url).query) == {key: [value] for key, value in {**query, "page": "2"}.items()}
    second = client.get(next_url).text
    assert "51–52 von 52" in second
    assert re.findall(r"<code>([0-9]+)</code>", second) == ["50", "51"]
    for view in ("list", "icons"):
        target = unescape(re.search(r'href="([^"]*view=' + view + r'[^"]*)"', second).group(1))
        assert parse_qs(urlsplit(target).query)["page"] == ["2"]
        assert "51–52 von 52" in client.get(target).text
    for page_arg in ("-10", "invalid", "0"):
        assert "1–50 von 53" in client.get("/devices?page=" + page_arg).text
    last = client.get("/devices?page=9999999999999999999999").text
    assert "51–53 von 53" in last and "Private OS" not in last
    assert "Keine Geräte gefunden" in client.get("/devices?q=unmatched&page=5").text


def test_group_counts_and_upgrade_index(client, clean_app):
    with clean_app.app_context():
        group = Group(name="Full")
        db.session.add_all([group, Group(name="Empty"), Device(name="A", rustdesk_id="1", group=group)])
        login(client)
        db.session.execute(db.text("DROP INDEX ix_devices_group_id"))
        db.session.commit()
        application._migrate_schema()
        application._migrate_schema()
        indexes = db.session.execute(db.text("PRAGMA index_list(devices)")).all()
        assert "ix_devices_group_id" in [row.name for row in indexes]
        engine = db.engine

    counts = []

    def observe(conn, cursor, statement, params, context, many):
        if "count(" in statement.lower() and "FROM devices" in statement:
            counts.append(statement)

    event.listen(engine, "before_cursor_execute", observe)
    try:
        page = client.get("/groups").text
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    assert "0 Gerät(e) zugeordnet" in page and "1 Gerät(e) zugeordnet" in page
    assert len(counts) == 1 and "GROUP BY" in counts[0]


def test_results_commit_once_and_refresh_settings(clean_app, monkeypatch):
    with clean_app.test_request_context():
        engine = db.engine
        db.session.add(Device(name="A", rustdesk_id="123"))
        db.session.commit()
        application._set_settings_bulk({"hbbs_host": "example.invalid", "status_last_ok": "0"})
        assert application._get_setting("status_last_ok") == "0"
        commits = []

        def observe(conn):
            commits.append(1)

        monkeypatch.setattr(application, "query_hbbs_online_status", lambda *args, **kwargs: SimpleNamespace(
            online={"123": True}, response_states_hex="01",
        ))
        event.listen(engine, "commit", observe)
        try:
            application._sync_hbbs_live_status(trigger="manual")
            assert len(commits) == 1
            assert Device.query.one().online and application._get_setting("status_last_ok") == "1"
            application._record_update_check({"ok": True, "release_notes": ["one", "two"]})
            assert len(commits) == 2
            assert application._get_setting("update_last_release_notes") == "one\ntwo"
        finally:
            event.remove(engine, "commit", observe)


def test_auto_status_lock_and_retry_after_error(client, clean_app, monkeypatch):
    with clean_app.app_context():
        login(client)
        application._set_settings_bulk({"status_source": "hbbs", "auto_status_enabled": "1"})
    token = set_csrf(client)

    def check():
        return client.post("/api/status/auto-check", headers={"X-CSRF-Token": token}, buffered=True).get_json()

    def fail(*, trigger):
        raise application.RustDeskLiveStatusError("offline")

    monkeypatch.setattr(application, "_sync_hbbs_live_status", fail)
    with (Path(clean_app.config["DATA_DIR"]) / ".hbbs-auto.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert check()["reason"] == "in_progress"
    assert check() == {"ok": False, "error": "offline"}
    assert check()["reason"] == "not_due"


@pytest.mark.parametrize("update", [False, True])
def test_batched_sqlite_import_reuses_ids_and_respects_blocklist(clean_app, tmp_path, update):
    source = tmp_path / "source.sqlite"
    with sqlite3.connect(source) as con:
        con.execute("CREATE TABLE peer (id TEXT, note TEXT)")
        rows = [(f"{i:04}", "example") for i in range(400)]
        rows.extend([("0399", "duplicate"), ("0399", "duplicate"), ("0400", "blocked"), ("", "empty")])
        con.executemany("INSERT INTO peer VALUES (?, ?)", rows)
    with clean_app.app_context():
        db.session.add_all([
            Device(name="First", rustdesk_id="0000"),
            Device(name="Second", rustdesk_id="0000"),
            ImportBlocklistEntry(rustdesk_id="0400"),
        ])
        db.session.commit()
        result = application._import_from_rustdesk_sqlite(source, "Imported", update)
        assert result["blocked"] == 1 and result["created"] == 399
        assert result["updated"] == (3 if update else 0)
        assert result["skipped"] == (1 if update else 4)
        assert Device.query.count() == 401
        assert Device.query.filter_by(rustdesk_id="0399").count() == 1
        first, second = Device.query.filter_by(rustdesk_id="0000").order_by(Device.id).all()
        assert (first.group_id is not None) == update
        assert second.group_id is None


def test_only_current_versioned_styles_and_scripts_are_immutable(client, clean_app):
    version = clean_app.config["APP_VERSION"]
    for asset in ("js/app.js", "css/app.css"):
        url = "/static/" + asset
        with client.get(url + "?v=" + version) as response:
            assert response.status_code == 200 and response.cache_control.immutable
            assert response.cache_control.max_age == 31536000
        for suffix in ("", "?v=other"):
            with client.get(url + suffix) as response:
                assert not response.cache_control.immutable
    with client.get("/static/missing.js?v=" + version) as response:
        assert not response.cache_control.immutable
    with client.get("/healthz?v=" + version) as response:
        assert not response.cache_control.immutable
