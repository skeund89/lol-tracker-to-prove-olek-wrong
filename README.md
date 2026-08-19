# LoL Duo Analyzer

Zeigt für zwei League-of-Legends-Spieler, wie oft sie im selben Team gespielt haben und
vergleicht die Winrate mit vs. ohne den Duo-Partner — als Zahlen-Beweis (oder Gegenbeweis)
für den Verdacht "geboostet".

## 1. Riot API Key holen

1. Auf <https://developer.riotgames.com/> mit deinem Riot-Account einloggen.
2. Auf der Startseite den **Development API Key** generieren.
3. **Wichtig:** Der Key läuft nach **24 Stunden** ab und muss danach neu generiert werden.

## 2. Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Kopiere `.env.example` nach `.env` und trage deinen Key ein:

```bash
cp .env.example .env
```

```
RIOT_API_KEY=RGAPI-dein-echter-key
```

Die `.env` wird **nicht** committet (siehe `.gitignore`).

## 3. Starten

```bash
streamlit run app.py
```

Im Browser (öffnet sich automatisch): Riot-IDs (`Name` + `TAG`) beider Spieler eingeben,
Cluster/Queue/Anzahl Spiele wählen und auf **Analysieren** klicken.

## 4. Tests

```bash
python test_analysis.py
```

## Hinweise

- Kein Login der Spieler nötig — nur die öffentlichen Riot-IDs (`Name#TAG`).
- Cluster-Zuordnung: EUW/EUNE/TR/RU → `europe`, NA/BR/LAN/LAS/OCE → `americas`, KR/JP → `asia`.
- Match-History reicht nur bis ca. Mitte 2021 zurück.
- Bei vielen Spielen dauert die Analyse wegen Rate-Limits spürbar (Fortschrittsbalken zeigt den Stand).
- Bei < 10 gemeinsamen Spielen wird ein Hinweis auf geringe Aussagekraft angezeigt.
