import os
import requests

BASE_URL = (
    os.environ.get("PRSOCIAL_API_BASE_URL", "").strip()
    or "https://api.pr.social/api/v1"
).rstrip("/")


class PRSocialAPI:
    """Small, read-only-first client for the PR.social API."""

    def __init__(self):
        self.token = os.environ.get("PRSOCIAL_API_TOKEN", "").strip()
        self.session = requests.Session()
        self.timeout = int(os.environ.get("PRSOCIAL_API_TIMEOUT", "30"))

    def request(self, method, endpoint, data=None):
        if not self.token:
            return {"error": "API token belum dikonfigurasi."}
        try:
            response = self.session.request(
                method=method,
                url=f"{BASE_URL}{endpoint}",
                params={"api_token": self.token},
                json=data,
                timeout=self.timeout
            )
            try:
                result = response.json()
            except ValueError:
                return {"error": "Respons API bukan JSON.", "http_status": response.status_code}
            if not isinstance(result, dict):
                return {"error": "Format respons API tidak valid."}
            if response.status_code >= 400:
                result.setdefault("error", f"HTTP error {response.status_code}")
            return result
        except requests.RequestException:
            return {"error": "Tidak dapat terhubung ke PR.social API."}

    def health(self):
        return self.services()

    def services(self):
        return self.request("GET", "/services")

    def get_orders(self, service_id, count=1):
        """Explicit task retrieval; not called by the background monitor."""
        try:
            service_id = int(service_id)
            count = int(count)
        except (TypeError, ValueError):
            return {"error": "service_id dan count harus berupa angka."}
        if service_id <= 0 or not 1 <= count <= 200:
            return {"error": "service_id harus positif dan count harus 1 sampai 200."}
        return self.request("POST", "/getOrders", {"service_id": service_id, "count": count})

    def report(self, data):
        """Explicit report method; not called automatically."""
        return self.request("POST", "/report", data)
