"""Kernlogik: gemeinsame Spiele von A und B erkennen und Winrates aggregieren."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TypedDict

MIN_GAMES_FOR_CONFIDENCE = 10


class MatchResult(TypedDict, total=False):
    match_id: str
    timestamp: datetime
    queue_id: int
    together: bool
    versus: bool
    win: bool | None
    a_champ: str
    b_champ: str | None


def analyze_match(match: dict, match_id: str, puuid_a: str, puuid_b: str) -> MatchResult | None:
    """Wertet ein einzelnes Match für das Paar (A, B) aus.

    Gibt None zurück, wenn Spieler A nicht Teil des Matches ist (sollte bei
    Matches aus A's eigener Historie nicht vorkommen, wird aber defensiv geprüft).
    """
    info = match["info"]
    participants = {p["puuid"]: p for p in info["participants"]}

    if puuid_a not in participants:
        return None

    a = participants[puuid_a]
    b = participants.get(puuid_b)

    timestamp = datetime.fromtimestamp(info["gameStartTimestamp"] / 1000, tz=timezone.utc)

    if b is None:
        return {
            "match_id": match_id,
            "timestamp": timestamp,
            "queue_id": info["queueId"],
            "together": False,
            "versus": False,
            "win": bool(a["win"]),
            "a_champ": a["championName"],
            "b_champ": None,
        }

    same_team = a["teamId"] == b["teamId"]
    return {
        "match_id": match_id,
        "timestamp": timestamp,
        "queue_id": info["queueId"],
        "together": same_team,
        "versus": not same_team,
        "win": bool(a["win"]) if same_team else None,
        "a_champ": a["championName"],
        "b_champ": b["championName"],
    }


def aggregate(results: list[MatchResult]) -> dict:
    """Aggregiert die Einzel-Match-Ergebnisse zu den Kennzahlen für die UI."""
    total_games = len(results)
    together = [r for r in results if r["together"]]
    apart = [r for r in results if not r["together"]]
    versus = [r for r in results if r.get("versus")]

    games_together = len(together)
    wins_together = sum(1 for r in together if r["win"])
    winrate_together = (wins_together / games_together * 100) if games_together else None

    games_apart = len(apart)
    wins_apart = sum(1 for r in apart if r["win"])
    winrate_apart = (wins_apart / games_apart * 100) if games_apart else None

    return {
        "total_games": total_games,
        "games_together": games_together,
        "wins_together": wins_together,
        "winrate_together": winrate_together,
        "games_apart": games_apart,
        "wins_apart": wins_apart,
        "winrate_apart": winrate_apart,
        "games_versus": len(versus),
        "share_together_pct": (games_together / total_games * 100) if total_games else 0.0,
        "low_confidence": games_together < MIN_GAMES_FOR_CONFIDENCE,
    }
