"""Instagram Business Login OAuth integration for PR.social Manager.

Requires META_INSTAGRAM_APP_ID, META_INSTAGRAM_APP_SECRET,
INSTAGRAM_REDIRECT_URI, FLASK_SECRET_KEY and META_TOKEN_ENCRYPTION_KEY.
Only stores encrypted tokens; never stores Instagram passwords.
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests
from cryptography.fernet import Fernet, InvalidToken
from flask import Blueprint, current_app, redirect, request, session, jsonify, url_for
import database

instagram_bp = Blueprint("instagram", __name__)
API_VERSION = os.environ.get("META_GRAPH_API_VERSION", "v25.0")
AUTHORIZE_URL = "https://www.instagram.com/oauth/authorize"
TOKEN_URL = "https://api.instagram.com/oauth/access_token"
LONG_TOKEN_URL = "https://graph.instagram.com/access_token"
PROFILE_URL = f"https://graph.instagram.com/{API_VERSION}/me"


def _config():
    keys = {
        "client_id": os.environ.get("META_INSTAGRAM_APP_ID", "").strip(),
        "client_secret": os.environ.get("META_INSTAGRAM_APP_SECRET", "").strip(),
        "redirect_uri": os.environ.get("INSTAGRAM_REDIRECT_URI", "").strip(),
        "fernet_key": os.environ.get("META_TOKEN_ENCRYPTION_KEY", "").strip(),
    }
    missing = [k for k, v in keys.items() if not v]
    if missing:
        raise RuntimeError("Konfigurasi Meta belum lengkap: " + ", ".join(missing))
    return keys


def _cipher():
    key = _config()["fernet_key"].encode("ascii")
    return Fernet(key)


def init_instagram_table():
    with database.connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS instagram_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ig_user_id TEXT UNIQUE NOT NULL,
                username TEXT NOT NULL,
                access_token_enc TEXT NOT NULL,
                token_expires_at TEXT,
                connected_at TEXT NOT NULL
            )
        """)


def list_instagram_accounts():
    with database.connect() as db:
        rows = db.execute(
            "SELECT id, ig_user_id, username, token_expires_at, connected_at "
            "FROM instagram_accounts ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]


def _save_account(profile, token, expires_in):
    encrypted = _cipher().encrypt(token.encode("utf-8")).decode("ascii")
    expiry = (datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))).isoformat()
    with database.connect() as db:
        existing = db.execute(
            "SELECT id FROM instagram_accounts WHERE ig_user_id=?",
            (str(profile["id"]),)
        ).fetchone()
        count = db.execute("SELECT COUNT(*) FROM instagram_accounts").fetchone()[0]
        if not existing and count >= 10:
            raise ValueError("Maksimal 10 akun Instagram.")
        if existing:
            db.execute(
                "UPDATE instagram_accounts SET username=?, access_token_enc=?, "
                "token_expires_at=?, connected_at=? WHERE ig_user_id=?",
                (profile["username"], encrypted, expiry,
                 datetime.now(timezone.utc).isoformat(), str(profile["id"]))
            )
        else:
            db.execute(
                "INSERT INTO instagram_accounts "
                "(ig_user_id, username, access_token_enc, token_expires_at, connected_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (str(profile["id"]), profile["username"], encrypted, expiry,
                 datetime.now(timezone.utc).isoformat())
            )


def _safe_error(message):
    database.log_event("INSTAGRAM_OAUTH_ERROR", str(message)[:300])
    return jsonify({"ok": False, "message": str(message)[:300]}), 400


@instagram_bp.get("/connect/instagram")
def connect_instagram():
    try:
        cfg = _config()
    except (RuntimeError, ValueError) as exc:
        return _safe_error(exc)
    state = secrets.token_urlsafe(32)
    session["instagram_oauth_state"] = state
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": "instagram_business_basic",
        "state": state,
    }
    return redirect(AUTHORIZE_URL + "?" + urlencode(params))


@instagram_bp.get("/oauth/instagram/callback")
def instagram_callback():
    returned_state = request.args.get("state", "")
    expected_state = session.pop("instagram_oauth_state", "")
    if not expected_state or not secrets.compare_digest(returned_state, expected_state):
        return _safe_error("Validasi OAuth gagal. Silakan mulai koneksi lagi.")
    if request.args.get("error"):
        return _safe_error("Login Instagram dibatalkan atau ditolak.")
    code = request.args.get("code", "").split("#", 1)[0]
    if not code:
        return _safe_error("Kode otorisasi tidak diterima.")
    try:
        cfg = _config()
        token_response = requests.post(
            TOKEN_URL,
            data={
                "client_id": cfg["client_id"],
                "client_secret": cfg["client_secret"],
                "grant_type": "authorization_code",
                "redirect_uri": cfg["redirect_uri"],
                "code": code,
            },
            timeout=(10, 30),
        )
        token_response.raise_for_status()
        token_data = token_response.json()
        short_token = token_data.get("access_token")
        if not short_token:
            raise ValueError("Meta tidak mengembalikan access token.")
        long_response = requests.get(
            LONG_TOKEN_URL,
            params={
                "grant_type": "ig_exchange_token",
                "client_secret": cfg["client_secret"],
                "access_token": short_token,
            },
            timeout=(10, 30),
        )
        long_response.raise_for_status()
        long_data = long_response.json()
        access_token = long_data.get("access_token")
        if not access_token:
            raise ValueError("Token jangka panjang tidak tersedia.")
        profile_response = requests.get(
            PROFILE_URL,
            params={"fields": "id,username", "access_token": access_token},
            timeout=(10, 30),
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
        if not profile.get("id") or not profile.get("username"):
            raise ValueError("Profil Instagram tidak lengkap.")
        _save_account(profile, access_token, long_data.get("expires_in", 5184000))
        database.log_event("INSTAGRAM_CONNECTED", "Akun @" + profile["username"] + " terhubung.")
        return redirect(url_for("home") + "?instagram=connected")
    except (requests.RequestException, ValueError, KeyError, RuntimeError) as exc:
        return _safe_error("Koneksi Instagram gagal: " + type(exc).__name__)


@instagram_bp.get("/api/instagram/accounts")
def instagram_accounts():
    return jsonify({"accounts": list_instagram_accounts(), "limit": 10})


@instagram_bp.delete("/api/instagram/accounts/<int:account_id>")
def disconnect_instagram(account_id):
    with database.connect() as db:
        row = db.execute(
            "SELECT username FROM instagram_accounts WHERE id=?", (account_id,)
        ).fetchone()
        if not row:
            return jsonify({"ok": False, "message": "Akun tidak ditemukan."}), 404
        db.execute("DELETE FROM instagram_accounts WHERE id=?", (account_id,))
    database.log_event("INSTAGRAM_DISCONNECTED", "Akun @" + row["username"] + " dilepas.")
    return jsonify({"ok": True, "message": "Akun Instagram dilepas."})


@instagram_bp.post("/api/instagram/accounts/<int:account_id>/refresh")
def refresh_instagram_token(account_id):
    try:
        with database.connect() as db:
            row = db.execute(
                "SELECT username, access_token_enc FROM instagram_accounts WHERE id=?",
                (account_id,)
            ).fetchone()
            if not row:
                return jsonify({"ok": False, "message": "Akun tidak ditemukan."}), 404
            old_token = _cipher().decrypt(row["access_token_enc"].encode("ascii")).decode("utf-8")
        response = requests.get(
            f"https://graph.instagram.com/{API_VERSION}/refresh_access_token",
            params={"grant_type": "ig_refresh_token", "access_token": old_token},
            timeout=(10, 30),
        )
        response.raise_for_status()
        payload = response.json()
        new_token = payload.get("access_token")
        if not new_token:
            raise ValueError("Meta tidak mengembalikan token baru.")
        encrypted = _cipher().encrypt(new_token.encode("utf-8")).decode("ascii")
        expiry = (datetime.now(timezone.utc) +
                  timedelta(seconds=int(payload.get("expires_in", 5184000)))).isoformat()
        with database.connect() as db:
            db.execute(
                "UPDATE instagram_accounts SET access_token_enc=?, token_expires_at=? WHERE id=?",
                (encrypted, expiry, account_id)
            )
        database.log_event("INSTAGRAM_TOKEN_REFRESH", "Token akun @" + row["username"] + " diperbarui.")
        return jsonify({"ok": True, "message": "Token akun @" + row["username"] + " berhasil diperbarui.",
                        "token_expires_at": expiry})
    except (requests.RequestException, ValueError, InvalidToken, RuntimeError) as exc:
        return jsonify({"ok": False, "message": "Pembaruan token gagal: " + type(exc).__name__}), 400


@instagram_bp.get("/api/instagram/config-status")
def instagram_config_status():
    required = ["META_INSTAGRAM_APP_ID", "META_INSTAGRAM_APP_SECRET",
                "INSTAGRAM_REDIRECT_URI", "FLASK_SECRET_KEY",
                "META_TOKEN_ENCRYPTION_KEY"]
    missing = [name for name in required if not os.environ.get(name)]
    return jsonify({"configured": not missing, "missing": missing})
