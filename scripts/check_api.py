import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

base_url = os.environ.get(
    "PRSOCIAL_API_BASE_URL", "https://api.pr.social/api/v1"
).rstrip("/")
token = os.environ.get("PRSOCIAL_API_TOKEN", "").strip()

result = {
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "ok": False,
    "service_count": None,
    "message": "",
}

if not token:
    result["message"] = "Token API belum dipasang di GitHub Secrets."
else:
    try:
        response = requests.get(
            f"{base_url}/services",
            params={"api_token": token},
            timeout=25,
        )
        response.raise_for_status()
        payload = response.json()

        if not isinstance(payload, dict) or payload.get("error"):
            result["message"] = "API mengembalikan respons error atau format tidak dikenal."
        else:
            services = payload.get("services")
            if isinstance(services, list):
                result.update(
                    ok=True,
                    service_count=len(services),
                    message="API terhubung dan daftar layanan berhasil dibaca.",
                )
            else:
                result["message"] = "Respons API tidak berisi daftar layanan yang valid."
    except requests.RequestException:
        result["message"] = "Gagal terhubung ke API PR.social. Periksa koneksi atau token."
    except ValueError:
        result["message"] = "Respons API bukan JSON yang valid."

output = Path("docs/status.json")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Monitor result: ok={result['ok']}; checked_at={result['checked_at']}")
if not result["ok"]:
    print(result["message"])
