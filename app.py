import os
import re
import secrets
from flask import Flask, request, jsonify, render_template_string
from api import PRSocialAPI
import database
from auth import protect
from instagram_oauth import instagram_bp, init_instagram_table

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=1024 * 1024,
)
api = PRSocialAPI()
protect(app)
init_instagram_table()
app.register_blueprint(instagram_bp)

HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101522">
<title>PR.social Manager</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:20px;background:#101522;color:#f4f5f8;font-family:Arial,sans-serif}
.container{max-width:850px;margin:auto}h1{color:#69a7ff}.card{background:#1c2638;border-radius:12px;padding:18px;margin:15px 0}
input,button{padding:12px;border-radius:7px;border:0;margin:5px 0}input{width:70%;background:#fff}
button{background:#397de0;color:white;cursor:pointer}.remove{background:#b83b4b}.item{padding:12px;border-bottom:1px solid #344258}
.small{color:#aebbd0;font-size:13px}.success{color:#6ee7b7}.warning{color:#fbbf24}
</style>
</head>
<body><div class="container">
<h1>PR.social Manager</h1><p class="small">Dashboard · Maksimal 10 akun Instagram</p>
<div class="card"><h3>Status API PR.social</h3><div id="apiStatus">Memeriksa koneksi...</div><button onclick="checkAPI()">Periksa API</button></div>
<div class="card"><h3>Koneksi Instagram resmi (Meta)</h3>
<p class="small">Hubungkan akun Instagram Business atau Creator. Password Instagram tidak disimpan.</p>
<a href="/connect/instagram"><button type="button">Connect Instagram</button></a>
<div id="igConfig" class="small"></div><div id="igAccounts"></div></div>
<div class="card"><h3>Daftar username (manual)</h3>
<p class="small">Daftar ini hanya catatan lokal; bukan koneksi OAuth.</p>
<input id="username" placeholder="Username Instagram"><button onclick="addAccount()">Tambah</button><div id="accounts"></div></div>
<div class="card"><h3>Layanan PR.social</h3><button onclick="loadServices()">Muat layanan</button><div id="services"></div></div>
<div class="card"><h3>Riwayat Aktivitas</h3><button onclick="loadEvents()">Segarkan</button><div id="events"></div></div>
</div>
<script>
async function apiCall(url, options={}) {
 const response=await fetch(url,options); const data=await response.json().catch(()=>({}));
 if(!response.ok) throw new Error(data.message||data.error||("HTTP "+response.status)); return data;
}
async function checkAPI(){try{const r=await apiCall('/api/status');document.getElementById('apiStatus').textContent=r.ok?'API terhubung':'Belum terhubung';}catch(e){document.getElementById('apiStatus').textContent=e.message;}}
async function loadAccounts(){try{const r=await apiCall('/api/accounts');const t=document.getElementById('accounts');t.replaceChildren();if(!r.accounts.length){t.textContent='Belum ada username.';return;}r.accounts.forEach(a=>{const d=document.createElement('div');d.className='item';d.textContent='@'+a.username+' ';const b=document.createElement('button');b.className='remove';b.textContent='Hapus';b.onclick=()=>removeAccount(a.id);d.appendChild(b);t.appendChild(d);});}catch(e){document.getElementById('accounts').textContent=e.message;}}
async function addAccount(){const username=document.getElementById('username').value;try{const r=await apiCall('/api/accounts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username})});alert(r.message);if(r.ok)document.getElementById('username').value='';loadAccounts();}catch(e){alert(e.message);}}
async function removeAccount(id){if(!confirm('Hapus username ini?'))return;try{await apiCall('/api/accounts/'+id,{method:'DELETE'});loadAccounts();}catch(e){alert(e.message);}}
async function loadInstagram(){try{const [r,c]=await Promise.all([apiCall('/api/instagram/accounts'),apiCall('/api/instagram/config-status')]);document.getElementById('igConfig').textContent=c.configured?'Konfigurasi Meta lengkap.':'Menunggu konfigurasi server Meta: '+c.missing.join(', ');const t=document.getElementById('igAccounts');t.replaceChildren();if(!r.accounts.length){t.textContent='Belum ada akun OAuth terhubung.';return;}r.accounts.forEach(a=>{const d=document.createElement('div');d.className='item';d.textContent='@'+a.username+' · token sampai '+(a.token_expires_at||'—')+' ';const refresh=document.createElement('button');refresh.textContent='Perbarui token';refresh.onclick=async()=>{try{const x=await apiCall('/api/instagram/accounts/'+a.id+'/refresh',{method:'POST'});alert(x.message);loadInstagram();}catch(e){alert(e.message);}};const b=document.createElement('button');b.className='remove';b.textContent='Putuskan';b.onclick=async()=>{if(!confirm('Putuskan akun @'+a.username+'?'))return;try{await apiCall('/api/instagram/accounts/'+a.id,{method:'DELETE'});loadInstagram();}catch(e){alert(e.message);}};d.append(refresh,b);t.appendChild(d);});}catch(e){document.getElementById('igConfig').textContent='Belum tersedia: '+e.message;}}
async function loadServices(){const t=document.getElementById('services');try{const r=await apiCall('/api/services');t.replaceChildren();if(r.error){t.textContent=r.error;return;}const items=r.services||[];if(!items.length){t.textContent='Tidak ada layanan.';return;}items.forEach(s=>{const d=document.createElement('div');d.className='item';d.textContent=(s.name||'Layanan')+' — ID: '+s.service_id;t.appendChild(d);});}catch(e){t.textContent=e.message;}}
async function loadEvents(){const t=document.getElementById('events');try{const r=await apiCall('/api/events');t.replaceChildren();if(!r.events.length){t.textContent='Belum ada aktivitas.';return;}r.events.forEach(e=>{const d=document.createElement('div');d.className='item';const b=document.createElement('b');b.textContent=e.category;const detail=document.createElement('div');detail.textContent=e.detail;const time=document.createElement('div');time.className='small';time.textContent=e.created_at;d.append(b,detail,time);t.appendChild(d);});}catch(e){t.textContent=e.message;}}
checkAPI();loadAccounts();loadInstagram();loadEvents();
</script></body></html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/healthz")
def healthz():
    return jsonify({"ok": True, "service": "prsocial-manager"})

@app.route("/api/status")
def status():
    result = api.health()
    if result.get("error"):
        return jsonify({"ok": False, "error": result["error"]})
    services = result.get("services", [])
    return jsonify({"ok": isinstance(services, list), "service_count": len(services) if isinstance(services, list) else 0})

@app.route("/api/accounts", methods=["GET", "POST"])
def accounts():
    if request.method == "GET":
        return jsonify({"accounts": database.get_accounts()})
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    if not re.fullmatch(r"@?[A-Za-z0-9._]{1,30}", username):
        return jsonify({"ok": False, "message": "Format username tidak valid."}), 400
    success, message = database.add_account(username)
    if success:
        database.log_event("ACCOUNT", message)
    return jsonify({"ok": success, "message": message}), (200 if success else 400)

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
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
