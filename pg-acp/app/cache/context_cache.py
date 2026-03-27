import time
from typing import Any, Dict, Optional


class ContextCache:
    def __init__(self, ttl_seconds: int = 30):
        self.ttl = ttl_seconds
        self._store: Dict[str, Dict[str, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)

        if not entry:
            return None

        if time.time() - entry["timestamp"] > self.ttl:
            del self._store[key]
            return None

        return entry["value"]

    def set(self, key: str, value: Any):
        self._store[key] = {
            "value": value,
            "timestamp": time.time()
        }

    def clear(self):
        self._store.clear()