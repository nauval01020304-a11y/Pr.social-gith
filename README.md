# PR.social Manager

Dashboard Flask untuk mengelola daftar akun, memeriksa koneksi PR.social API,
melihat daftar layanan, dan membaca riwayat aktivitas.

## Fitur saat ini
- Dashboard web dengan HTTP Basic Authentication.
- Daftar maksimum 10 username.
- Pemeriksaan koneksi melalui endpoint layanan API.
- Riwayat aktivitas lokal.
- Worker monitoring read-only (`monitor.py`).

## Batasan keselamatan
Worker hanya memeriksa ketersediaan API dan jumlah layanan. Ia tidak otomatis
mengambil assignment, melakukan follow/like/comment, atau mengirim laporan
penyelesaian. Gunakan API sesuai ketentuan penyedia dan platform sosial.

## Environment variables
- `PRSOCIAL_API_TOKEN`: token API PR.social.
- `ADMIN_USERNAME`: username login dashboard.
- `ADMIN_PASSWORD`: password login dashboard.
- `DB_PATH`: path database SQLite, misalnya `/var/data/prsocial.db`.
- `PRSOCIAL_API_BASE_URL`: opsional, default `https://api.pr.social/api/v1`.
- `PRSOCIAL_API_TIMEOUT`: opsional, default `30`.
- `MONITOR_INTERVAL`: opsional, detik; default `300`.

Jangan menyimpan token, password, database, atau file `.env` di GitHub.

## Menjalankan lokal
~~~bash
pip install -r requirements.txt
export PRSOCIAL_API_TOKEN="..."
export ADMIN_USERNAME="admin"
export ADMIN_PASSWORD="ganti-dengan-password-kuat"
python app.py
~~~

Untuk menjalankan monitoring secara terpisah:
~~~bash
python monitor.py
~~~

## Deployment
Dashboard dan worker adalah dua proses berbeda. Hosting harus mendukung proses
web dan background worker serta penyimpanan persisten untuk SQLite. Paket gratis
yang tidur atau menghentikan worker tidak memenuhi kebutuhan monitoring 24/7.
