import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

base_url = (
    os.environ.get("PRSOCIAL_API_BASE_URL", "").strip()
    or "https://api.pr.social/api/v1"
).rstrip("/")
token = os.environ.get("PRSOCIAL_API_TOKEN", "").strip()

result = {
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "ok": False,
    "service_count": None,
    "message": "",
}

if not token:
    result["message"] = "Token API belum tersedia di environment workflow."
else:
    try:
        response = requests.get(
            f"{base_url}/services",
            params={"api_token": token},
            timeout=(10, 25),
        )

        if response.status_code in (401, 403):
            result["message"] = (
                f"API menolak autentikasi (HTTP {response.status_code}). "
                "Periksa token dan izin API."
            )
        elif response.status_code >= 400:
            result["message"] = f"Server API mengembalikan HTTP {response.status_code}."
        else:
            try:
                payload = response.json()
            except ValueError:
                result["message"] = (
                    f"API merespons HTTP {response.status_code}, tetapi bukan JSON."
                )
            else:
                if not isinstance(payload, dict):
                    result["message"] = "Format respons API bukan objek JSON."
                elif payload.get("error"):
                    result["message"] = "API mengembalikan error pada respons."
                elif isinstance(payload.get("services"), list):
                    result.update(
                        ok=True,
                        service_count=len(payload["services"]),
                        message="API terhubung dan daftar layanan berhasil dibaca.",
                    )
                else:
                    result["message"] = (
                        "Respons API tidak berisi daftar layanan yang valid."
                    )

    except requests.exceptions.Timeout:
        result["message"] = "Koneksi ke API mengalami timeout."
    except requests.exceptions.SSLError:
        result["message"] = "Koneksi SSL/TLS ke API gagal."
    except requests.exceptions.ConnectionError:
        result["message"] = (
            "Tidak dapat membuka koneksi ke host API. "
            "Periksa DNS, jaringan, atau alamat API."
        )
    except requests.exceptions.RequestException as exc:
        result["message"] = (
            "Permintaan API gagal (" + type(exc).__name__ + ")."
        )

output = Path("docs/status.json")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + chr(10),
    encoding="utf-8",
)
print(
    f"Monitor result: ok={result['ok']}; "
    f"checked_at={result['checked_at']}"
)
print(result["message"])
