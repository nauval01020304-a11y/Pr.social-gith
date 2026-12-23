
import os
import requests

BASE_URL = "https://api.pr.social/api/v1"


class PRSocialAPI:
    def __init__(self):
        self.token = os.environ.get("PRSOCIAL_API_TOKEN", "")
        self.session = requests.Session()
        self.timeout = 30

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
                return {
                    "error": "Respons API bukan JSON.",
                    "http_status": response.status_code
                }

            if not isinstance(result, dict):
                return {"error": "Format respons API tidak valid."}

            if response.status_code >= 400:
                result.setdefault(
                    "error",
                    f"HTTP error {response.status_code}"
                )

            return result

        except requests.RequestException as error:
            return {"error": str(error)}

    def health(self):
        try:
            response = self.session.get(
                f"{BASE_URL}/health",
                timeout=self.timeout
            )
            return response.json()
        except requests.RequestException as error:
            return {"error": str(error)}

    def services(self):
        return self.request("GET", "/services")

    def get_orders(self, service_id, count=1):
        if not 1 <= int(count) <= 200:
            return {"error": "Jumlah tugas harus 1 sampai 200."}

        return self.request(
            "POST",
            "/getOrders",
            {
                "service_id": int(service_id),
                "count": int(count)
            }
        )

    def report(self, data):
        return self.request("POST", "/report", data)

    def get_order(self, data):
        return self.request("GET", "/getOrder", data)

    def check(self, data):
        return self.request("GET", "/check", data)
