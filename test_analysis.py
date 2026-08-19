"""Selbsttest für analysis.py mit Dummy-Daten (kein echter API-Call)."""
from analysis import aggregate, analyze_match

PUUID_A = "puuid-a"
PUUID_B = "puuid-b"
PUUID_C = "puuid-c"


def make_match(participants, queue_id=420, timestamp_ms=1_650_000_000_000):
    return {
        "info": {
            "queueId": queue_id,
            "gameStartTimestamp": timestamp_ms,
            "participants": participants,
        }
    }


def participant(puuid, team_id, win, champ):
    return {"puuid": puuid, "teamId": team_id, "win": win, "championName": champ}


def test_same_team_win():
    match = make_match(
        [
            participant(PUUID_A, 100, True, "Ahri"),
            participant(PUUID_B, 100, True, "Lulu"),
            participant(PUUID_C, 200, False, "Zed"),
        ]
    )
    result = analyze_match(match, "M1", PUUID_A, PUUID_B)
    assert result is not None
    assert result["together"] is True
    assert result["win"] is True
    assert result["a_champ"] == "Ahri"
    assert result["b_champ"] == "Lulu"


def test_different_team():
    match = make_match(
        [
            participant(PUUID_A, 100, True, "Ahri"),
            participant(PUUID_B, 200, False, "Lulu"),
        ]
    )
    result = analyze_match(match, "M2", PUUID_A, PUUID_B)
    assert result is not None
    assert result["together"] is False
    assert result["versus"] is True
    assert result["win"] is None


def test_b_not_in_match():
    match = make_match(
        [
            participant(PUUID_A, 100, False, "Ahri"),
            participant(PUUID_C, 200, True, "Zed"),
        ]
    )
    result = analyze_match(match, "M3", PUUID_A, PUUID_B)
    assert result is not None
    assert result["together"] is False
    assert result["b_champ"] is None
    assert result["win"] is False


def test_a_not_in_match_returns_none():
    match = make_match(
        [
            participant(PUUID_B, 100, True, "Lulu"),
            participant(PUUID_C, 200, False, "Zed"),
        ]
    )
    result = analyze_match(match, "M4", PUUID_A, PUUID_B)
    assert result is None


def test_aggregate_winrates():
    results = [
        {"together": True, "versus": False, "win": True},
        {"together": True, "versus": False, "win": True},
        {"together": True, "versus": False, "win": False},
        {"together": False, "versus": False, "win": False},
        {"together": False, "versus": False, "win": True},
    ]
    stats = aggregate(results)
    assert stats["total_games"] == 5
    assert stats["games_together"] == 3
    assert stats["wins_together"] == 2
    assert round(stats["winrate_together"], 2) == round(2 / 3 * 100, 2)
    assert stats["games_apart"] == 2
    assert stats["wins_apart"] == 1
    assert stats["winrate_apart"] == 50.0
    assert stats["low_confidence"] is True


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"OK: {t.__name__}")
    print(f"\n{len(tests)} Tests erfolgreich.")
