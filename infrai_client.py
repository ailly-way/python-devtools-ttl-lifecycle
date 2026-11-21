import json
import os
import time
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc", api_key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def call(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            request = Request(self.base_url + path, data=payload, method=method,
                              headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
            try:
                with urlopen(request, timeout=20) as response:
                    status, raw = response.status, response.read()
            except HTTPError as error:
                status, raw = error.code, error.read()
                if status == 429 and attempt < 3:
                    delay = float(error.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
                if status >= 500 and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
            except URLError:
                if attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
            return envelope.get("data")
        raise RuntimeError("request retries exhausted")

    def create_bucket(self, name: str) -> Any:
        return self.call("POST", "/v1/storage/bucket/create", {"name": name})

    def set_lifecycle(self, bucket: str, rules: list[Dict[str, Any]]) -> Any:
        return self.call("POST", f"/v1/storage/bucket/set_lifecycle/{bucket}", {"rules": rules})

    def create_sweep(self, cron_expr: str, task: str) -> Any:
        return self.call("POST", "/v1/cron/create", {"cron_expr": cron_expr, "task": task})


infrai = InfraiClient
