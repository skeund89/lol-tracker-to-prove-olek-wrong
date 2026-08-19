"""Streamlit-UI: LoL Duo Analyzer.

Zeigt, wie oft zwei Spieler im selben Team gespielt haben und vergleicht
die Winrate mit vs. ohne den Duo-Partner.
"""
from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from analysis import MIN_GAMES_FOR_CONFIDENCE, aggregate, analyze_match
from pdf_export import build_pdf
from riot_client import CLUSTERS, QUEUES, RiotApiError, RiotClient

load_dotenv()

st.set_page_config(page_title="LoL Duo Analyzer", page_icon="🎮", layout="centered")
st.title("🎮 LoL Duo Analyzer")
st.caption(
    "Prüft anhand öffentlicher Match-Daten, wie oft zwei Spieler zusammen im Team waren "
    "und ob die Winrate zu zweit auffällig von der Solo-Winrate abweicht."
)

api_key = os.getenv("RIOT_API_KEY", "")
if not api_key:
    st.error(
        "Kein RIOT_API_KEY gefunden. Lege eine `.env`-Datei an (siehe `.env.example`) "
        "mit deinem Riot Development API Key."
    )
    st.stop()

with st.form("analyze_form"):
    st.subheader("Spieler A – der vermeintlich Geboostete")
    col_a1, col_a2 = st.columns([3, 1])
    a_name = col_a1.text_input("Name", key="a_name", placeholder="z.B. Beispiel")
    a_tag = col_a2.text_input("TAG", key="a_tag", placeholder="EUW")

    st.subheader("Spieler B – der Duo-Partner / Booster")
    col_b1, col_b2 = st.columns([3, 1])
    b_name = col_b1.text_input("Name", key="b_name", placeholder="z.B. Freund")
    b_tag = col_b2.text_input("TAG", key="b_tag", placeholder="EUW")

    col_c1, col_c2 = st.columns(2)
    cluster = col_c1.selectbox("Cluster", CLUSTERS, index=CLUSTERS.index("europe"))
    queue_label = col_c2.selectbox("Queue", list(QUEUES.keys()), index=0)

    num_games = st.slider("Anzahl der zu analysierenden Spiele von A", min_value=20, max_value=500, value=100, step=10)

    submitted = st.form_submit_button("Analysieren", type="primary")

if not submitted:
    st.info("Fülle das Formular aus und klicke auf **Analysieren**.")
    st.stop()

if not (a_name and a_tag and b_name and b_tag):
    st.error("Bitte Name und TAG für beide Spieler ausfüllen.")
    st.stop()

client = RiotClient(api_key=api_key, cluster=cluster)
queue_id = QUEUES[queue_label]

try:
    with st.spinner(f"Suche PUUID von {a_name}#{a_tag} ..."):
        puuid_a = client.get_puuid(a_name, a_tag)
    with st.spinner(f"Suche PUUID von {b_name}#{b_tag} ..."):
        puuid_b = client.get_puuid(b_name, b_tag)

    with st.spinner(f"Lade Match-Liste von {a_name}#{a_tag} ..."):
        match_ids = client.get_match_ids(puuid_a, total=num_games, queue=queue_id)

    if not match_ids:
        st.warning("Keine Matches gefunden (evtl. falsche Queue-Auswahl oder Spieler hat keine Spiele).")
        st.stop()

    st.write(f"{len(match_ids)} Match(es) gefunden. Lade Details ...")
    progress = st.progress(0.0)
    results = []
    for i, match_id in enumerate(match_ids, start=1):
        match = client.get_match(match_id)
        result = analyze_match(match, match_id, puuid_a, puuid_b)
        if result is not None:
            results.append(result)
        progress.progress(i / len(match_ids))
    progress.empty()

except RiotApiError as exc:
    if exc.status_code == 404:
        st.error(f"Riot-ID nicht gefunden: {exc}")
    elif exc.status_code in (401, 403):
        st.error(f"Problem mit dem API-Key: {exc}\n\nDev-Keys laufen nach 24h ab – ggf. neuen Key generieren.")
    elif exc.status_code == 429:
        st.error(f"Rate-Limit überschritten und Retry fehlgeschlagen: {exc}")
    else:
        st.error(f"Riot-API-Fehler: {exc}")
    st.stop()
except Exception as exc:  # unerwartete Netzwerk-/Parsingfehler
    st.error(f"Unerwarteter Fehler: {exc}")
    st.stop()

stats = aggregate(results)
together_results = [r for r in results if r["together"]]

st.divider()
st.subheader("Ergebnis")

meta = {
    "a_name": a_name,
    "a_tag": a_tag,
    "b_name": b_name,
    "b_tag": b_tag,
    "cluster": cluster,
    "queue_label": queue_label,
    "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
}
pdf_bytes = build_pdf(meta, stats, together_results)
st.download_button(
    "📄 Auswertung als PDF herunterladen",
    data=pdf_bytes,
    file_name=f"lol-duo-analyse_{a_name}-{a_tag}_vs_{b_name}-{b_tag}.pdf",
    mime="application/pdf",
)

col1, col2, col3 = st.columns(3)
col1.metric("Analysierte Spiele (A)", stats["total_games"])
col2.metric("Gemeinsame Spiele mit B", stats["games_together"])
col3.metric("Anteil gemeinsam", f"{stats['share_together_pct']:.1f}%")

col4, col5 = st.columns(2)
winrate_together = stats["winrate_together"]
winrate_apart = stats["winrate_apart"]
col4.metric(
    "Winrate mit B",
    f"{winrate_together:.1f}%" if winrate_together is not None else "–",
    help=f"{stats['wins_together']}/{stats['games_together']} Siege",
)
col5.metric(
    "Winrate ohne B",
    f"{winrate_apart:.1f}%" if winrate_apart is not None else "–",
    help=f"{stats['wins_apart']}/{stats['games_apart']} Siege",
)

if stats["low_confidence"]:
    st.warning(
        f"Nur {stats['games_together']} gemeinsame(s) Spiel(e) gefunden "
        f"(< {MIN_GAMES_FOR_CONFIDENCE}). Die Winrate-Differenz ist bei so wenigen "
        "Spielen statistisch wenig aussagekräftig."
    )

if winrate_together is not None and winrate_apart is not None:
    chart_df = pd.DataFrame(
        {
            "Winrate (%)": [winrate_together, winrate_apart],
        },
        index=["Mit B", "Ohne B"],
    )
    st.bar_chart(chart_df)

if together_results:
    st.subheader(f"Gemeinsame Spiele ({len(together_results)})")
    df = pd.DataFrame(
        [
            {
                "Match-ID": r["match_id"],
                "Datum": r["timestamp"].strftime("%Y-%m-%d %H:%M"),
                "Queue": r["queue_id"],
                "Champion A": r["a_champ"],
                "Champion B": r["b_champ"],
                "Ergebnis": "Win" if r["win"] else "Loss",
            }
            for r in sorted(together_results, key=lambda r: r["timestamp"], reverse=True)
        ]
    )
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("Keine gemeinsamen Spiele im selben Team gefunden.")

st.caption(
    "Hinweis: Riot-Match-History reicht nur bis ca. Mitte 2021 zurück. "
    f"Analysierte Queue: {queue_label}. Cluster: {cluster}."
)
