
from flask import Flask, request, jsonify, render_template_string
from api import PRSocialAPI
import database
import re
from auth import protect

app = Flask(__name__)
api = PRSocialAPI()
protect(app)

HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PR.social Manager</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    padding: 20px;
    background: #101522;
    color: #f4f5f8;
    font-family: Arial, sans-serif;
}
.container { max-width: 850px; margin: auto; }
h1 { color: #69a7ff; }
.card {
    background: #1c2638;
    border-radius: 12px;
    padding: 18px;
    margin: 15px 0;
}
input, button {
    padding: 12px;
    border-radius: 7px;
    border: 0;
    margin: 5px 0;
}
input { width: 70%; background: #fff; }
button {
    background: #397de0;
    color: white;
    cursor: pointer;
}
.remove { background: #b83b4b; }
.item {
    padding: 12px;
    border-bottom: 1px solid #344258;
}
.small { color: #aebbd0; font-size: 13px; }
</style>
</head>
<body>
<div class="container">
<h1>PR.social Manager</h1>
<p class="small">API Dashboard · Maksimal 10 akun</p>

<div class="card">
<h3>Status API</h3>
<div id="apiStatus">Memeriksa koneksi...</div>
<button onclick="checkAPI()">Periksa API</button>
</div>

<div class="card">
<h3>Kelola Akun</h3>
<input id="username" placeholder="Username Instagram">
<button onclick="addAccount()">Tambah</button>
<div id="accounts"></div>
</div>

<div class="card">
<h3>Layanan PR.social</h3>
<button onclick="loadServices()">Muat layanan</button>
<div id="services"></div>
</div>

<div class="card">
<h3>Riwayat Aktivitas</h3>
<button onclick="loadEvents()">Segarkan</button>
<div id="events"></div>
</div>
</div>

<script>
async function apiCall(url, options={}) {
    const response = await fetch(url, options);
    return await response.json();
}

async function checkAPI() {
    const result = await apiCall('/api/status');
    document.getElementById('apiStatus').textContent =
        result.ok ? 'API terhubung' : (result.error || 'Belum terhubung');
}

async function loadAccounts() {
    const result = await apiCall('/api/accounts');
    document.getElementById('accounts').innerHTML =
        result.accounts.map(a => `
        <div class="item">
        @${a.username}
        <button class="remove" onclick="removeAccount(${a.id})">Hapus</button>
        </div>`).join('') || 'Belum ada akun.';
}

async function addAccount() {
    const username = document.getElementById('username').value;
    const result = await apiCall('/api/accounts', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({username})
    });
    alert(result.message);
    document.getElementById('username').value = '';
    loadAccounts();
}

async function removeAccount(id) {
    if (!confirm('Hapus akun ini?')) return;
    const result = await apiCall('/api/accounts/' + id, {
        method: 'DELETE'
    });
    alert(result.message);
    loadAccounts();
}

async function loadServices() {
    const result = await apiCall('/api/services');
    const target = document.getElementById('services');
    if (result.error) {
        target.textContent = result.error;
        return;
    }
    target.innerHTML = (result.services || []).map(s =>
        `<div class="item">${s.name || 'Layanan'} — ID: ${s.service_id}</div>`
    ).join('') || 'Tidak ada layanan.';
}

async function loadEvents() {
    const result = await apiCall('/api/events');
    document.getElementById('events').innerHTML =
        result.events.map(e =>
        `<div class="item"><b>${e.category}</b><br>${e.detail}<br>
        <span class="small">${e.created_at}</span></div>`
        ).join('') || 'Belum ada aktivitas.';
}

loadAccounts();
loadEvents();
checkAPI();
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/status")
def status():
    result = api.health()
    if result.get("error"):
        return jsonify({"ok": False, "error": result["error"]})
    return jsonify({"ok": True, "data": result})


@app.route("/api/accounts", methods=["GET", "POST"])
def accounts():
    if request.method == "GET":
        return jsonify({"accounts": database.get_accounts()})

    data = request.get_json(silent=True) or {}
    username = str(data.get("username", ""))

    if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username.lstrip("@")):
        return jsonify({
            "ok": False,
            "message": "Format username tidak valid."
        }), 400

    success, message = database.add_account(username)
    if success:
        database.log_event("ACCOUNT", message)

    return jsonify({"ok": success, "message": message})


@app.route("/api/accounts/<int:account_id>", methods=["DELETE"])
def delete_account(account_id):
    database.remove_account(account_id)
    database.log_event("ACCOUNT", f"Akun ID {account_id} dihapus.")
    return jsonify({"ok": True, "message": "Akun dihapus."})


@app.route("/api/services")
def services():
    result = api.services()

    if result.get("error"):
        return jsonify(result)

    return jsonify(result)


@app.route("/api/events")
def events():
    return jsonify({"events": database.get_events()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
