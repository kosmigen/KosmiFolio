import json
import logging
import re
from threading import Lock
from time import monotonic

from .provider import DEMO_CODES, FundDataUnavailable, FundSession


logger = logging.getLogger(__name__)
CATALOG_URL = "https://fund.eastmoney.com/js/fundcode_search.js"


def load_directory() -> dict[str, tuple[str, str]]:
    # The upstream file is a JS assignment. Only decode its JSON data, never execute it.
    with FundSession() as session:
        response = session.get(CATALOG_URL)
        response.raise_for_status()
    data = response.content.decode("utf-8-sig").strip()
    rows = json.loads(data.removeprefix("var r =").removesuffix(";"))
    directory = {}
    for row in rows:
        if not isinstance(row, list) or len(row) < 3 or not all(isinstance(s, str) for s in row[:3]):
            continue
        code, initials, name = row[:3]
        if re.fullmatch("[0-9]{6}", code) and code not in DEMO_CODES and name.strip():
            directory[code] = (name.strip(), initials.casefold())
    if not directory:
        raise ValueError("Empty fund directory")
    return directory


class FundCatalog:
    """Fetch the public directory on demand, and keep all matching local."""

    def __init__(self):
        self._lock = Lock()
        self._directory: dict[str, tuple[str, str]] = {}
        self._refresh_at = 0.0

    def _entries(self) -> dict[str, tuple[str, str]]:
        with self._lock:
            if monotonic() >= self._refresh_at:
                try:
                    self._directory = load_directory()
                    self._refresh_at = monotonic() + 86400
                except (OSError, ValueError, TypeError) as exc:
                    logger.warning("Fund directory unavailable (%s)", type(exc).__name__)
                    self._refresh_at = monotonic() + 60
            if not self._directory:
                raise FundDataUnavailable("名称检索暂不可用，可直接添加六位代码。")
            return self._directory

    def search(self, query: str) -> list[dict[str, str]]:
        key = "".join(query.split()).casefold()
        if not key or key in DEMO_CODES:
            return []
        matches = []
        for code, (name, initials) in self._entries().items():
            label = "".join(name.split()).casefold()
            if code == key or label == key:
                priority = 0
            elif code.startswith(key) or label.startswith(key) or initials.startswith(key):
                priority = 1
            elif key in label or key in initials:
                priority = 2
            else:
                continue
            matches.append((priority, code, name))
        return [{"code": code, "name": name} for _, code, name in sorted(matches)[:20]]

    def name(self, code: str) -> str:
        try:
            entry = self._entries().get(code)
        except FundDataUnavailable:
            return code
        return entry[0] if entry else code
