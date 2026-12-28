"""Client Python de l'API MaintAI."""
import httpx


class APIError(Exception):
    """L'API a répondu avec un code d'erreur."""

    def __init__(self, status_code: int, detail):
        super().__init__(f"Erreur {status_code} : {detail}")
        self.status_code = status_code
        self.detail = detail


class MaintaiClient:
    def __init__(self, url: str = "http://localhost:8000", api_key: str | None = None,
                 http: httpx.Client | None = None):
        self.http = http or httpx.Client(base_url=url, timeout=5.0)
        self.api_key = api_key

    def health(self) -> dict:
        return self._read(self.http.get("/health"))

    def predict(self, reading: dict) -> dict:
        headers = {"X-API-Key": self.api_key} if self.api_key else {}
        return self._read(self.http.post("/v1/predict", json=reading, headers=headers))

    @staticmethod
    def _read(response: httpx.Response) -> dict:
        if response.status_code != 200:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise APIError(response.status_code, detail)
        return response.json()
