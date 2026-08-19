"""Dünner Wrapper um die Riot-API-Endpoints ACCOUNT-V1 und MATCH-V5.

Kapselt Rate-Limit-Handling (429 + Retry-After), sanftes Throttling
und die für dieses Projekt benötigten drei Calls.
"""
from __future__ import annotations

import time
from urllib.parse import quote

import requests

CLUSTERS = ["europe", "americas", "asia"]

# Relevante Queue-IDs für die UI-Auswahl.
QUEUES = {
    "Ranked Solo/Duo (420)": 420,
    "Ranked Flex (440)": 440,
    "Normal Draft (400)": 400,
    "Normal Blind (430)": 430,
    "ARAM (450)": 450,
    "Alle Queues": None,
}


class RiotApiError(Exception):
    """Fehler bei einem Riot-API-Call, angereichert mit Statuscode."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


class RiotClient:
    def __init__(self, api_key: str, cluster: str = "europe", throttle_seconds: float = 0.05):
        if not api_key:
            raise ValueError("Kein API-Key übergeben.")
        self.api_key = api_key
        self.cluster = cluster
        self.base = f"https://{cluster}.api.riotgames.com"
        self.headers = {"X-Riot-Token": api_key}
        self.throttle_seconds = throttle_seconds

    def _get(self, path: str, params: dict | None = None, max_retries: int = 5):
        attempt = 0
        while True:
            response = requests.get(self.base + path, headers=self.headers, params=params, timeout=15)

            if response.status_code == 429:
                attempt += 1
                if attempt > max_retries:
                    raise RiotApiError(429, "Rate-Limit wiederholt überschritten, breche ab.")
                wait = int(response.headers.get("Retry-After", "1"))
                time.sleep(wait + 1)
                continue

            if response.status_code == 401:
                raise RiotApiError(401, "API-Key fehlt oder ist ungültig.")
            if response.status_code == 403:
                raise RiotApiError(403, "API-Key abgelaufen oder ohne Berechtigung (Dev-Keys laufen nach 24h ab).")
            if response.status_code == 404:
                raise RiotApiError(404, "Nicht gefunden (falsche Riot-ID, TAG oder Match-ID?).")

            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                raise RiotApiError(response.status_code, f"Riot-API-Fehler {response.status_code}: {exc}") from exc

            time.sleep(self.throttle_seconds)
            return response.json()

    def get_puuid(self, game_name: str, tag_line: str) -> str:
        game_name_enc = quote(game_name.strip(), safe="")
        tag_line_enc = quote(tag_line.strip().lstrip("#"), safe="")
        data = self._get(f"/riot/account/v1/accounts/by-riot-id/{game_name_enc}/{tag_line_enc}")
        return data["puuid"]

    def get_match_ids(self, puuid: str, total: int, queue: int | None = None) -> list[str]:
        ids: list[str] = []
        start = 0
        while len(ids) < total:
            count = min(100, total - len(ids))
            params = {"start": start, "count": count}
            if queue:
                params["queue"] = queue
            batch = self._get(f"/lol/match/v5/matches/by-puuid/{puuid}/ids", params)
            if not batch:
                break
            ids.extend(batch)
            start += count
        return ids

    def get_match(self, match_id: str) -> dict:
        return self._get(f"/lol/match/v5/matches/{match_id}")
