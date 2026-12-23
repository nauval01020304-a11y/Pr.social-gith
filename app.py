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
body { margin: 0; padding: 20px; background: #101522; color: #f4f5f8; font-family: Arial, sans-serif; }
.container { max-width: 850px; margin: auto; }
h1 { color: #69a7ff; }
.card { background: #1c2638; border-radius: 12px; padding: 18px; margin: 15px 0; }
input, button { padding: 12px; border-radius: 7px; border: 0; margin: 5px 0; }
input { width: 70%; background: #fff; }
button { background: #397de0; color: white; cursor: pointer; }
.remove { background: #b83b4b; }
.item { padding: 12px; border-bottom: 1px solid #344258; }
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
    if (!response.ok) throw new Error("HTTP " + response.status);
    return await response.json();
}
async function checkAPI() {
    try {
        const result = await apiCall('/api/status');
        document.getElementById('apiStatus').textContent =
            result.ok ? 'API terhubung' : (result.error || 'Belum terhubung');
    } catch (error) {
        document.getElementById('apiStatus').textContent = error.message;
    }
}
async function loadAccounts() {
    try {
        const result = await apiCall('/api/accounts');
        const target = document.getElementById('accounts');
        target.replaceChildren();
        if (!result.accounts.length) { target.textContent = 'Belum ada akun.'; return; }
        result.accounts.forEach(account => {
            const item = document.createElement('div');
            item.className = 'item';
            item.textContent = '@' + account.username + ' ';
            const button = document.createElement('button');
            button.className = 'remove';
            button.textContent = 'Hapus';
            button.onclick = () => removeAccount(account.id);
            item.appendChild(button);
            target.appendChild(item);
        });
    } catch (error) {
        document.getElementById('accounts').textContent = error.message;
    }
}
async function addAccount() {
    const username = document.getElementById('username').value;
    try {
        const result = await apiCall('/api/accounts', {
            method: 'POST',
            headers: {'Content-Type':'application/json'},
            body: JSON.stringify({username})
        });
        alert(result.message);
        if (result.ok) document.getElementById('username').value = '';
        loadAccounts();
    } catch (error) { alert(error.message); }
}
async function removeAccount(id) {
    if (!confirm('Hapus akun ini?')) return;
    try {
        const result = await apiCall('/api/accounts/' + id, {method: 'DELETE'});
        alert(result.message);
        loadAccounts();
    } catch (error) { alert(error.message); }
}
async function loadServices() {
    const target = document.getElementById('services');
    try {
        const result = await apiCall('/api/services');
        target.replaceChildren();
        if (result.error) { target.textContent = result.error; return; }
        const services = result.services || [];
        if (!services.length) { target.textContent = 'Tidak ada layanan.'; return; }
        services.forEach(service => {
            const item = document.createElement('div');
            item.className = 'item';
            item.textContent = (service.name || 'Layanan') + ' — ID: ' + service.service_id;
            target.appendChild(item);
        });
    } catch (error) { target.textContent = error.message; }
}
async function loadEvents() {
    const target = document.getElementById('events');
    try {
        const result = await apiCall('/api/events');
        target.replaceChildren();
        if (!result.events.length) { target.textContent = 'Belum ada aktivitas.'; return; }
        result.events.forEach(event => {
            const item = document.createElement('div');
            item.className = 'item';
            const title = document.createElement('b');
            title.textContent = event.category;
            const detail = document.createElement('div');
            detail.textContent = event.detail;
            const time = document.createElement('div');
            time.className = 'small';
            time.textContent = event.created_at;
            item.append(title, detail, time);
            target.appendChild(item);
        });
    } catch (error) { target.textContent = error.message; }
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
        return jsonify({"ok": False, "message": "Format username tidak valid."}), 400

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
    return jsonify(api.services())


@app.route("/api/events")
def events():
    return jsonify({"events": database.get_events()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
