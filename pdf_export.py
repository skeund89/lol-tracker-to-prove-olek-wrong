"""Erzeugt eine PDF-Zusammenfassung der Duo-Auswertung (zum Download in der UI)."""
from __future__ import annotations

from fpdf import FPDF

from analysis import MIN_GAMES_FOR_CONFIDENCE

BAR_MAX_WIDTH_MM = 100


def _draw_winrate_bar(pdf: FPDF, label: str, pct: float) -> None:
    y = pdf.get_y()
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(28, 6, label)

    bar_x = pdf.get_x()
    width = max(1.0, BAR_MAX_WIDTH_MM * pct / 100)
    pdf.set_fill_color(70, 130, 180)
    pdf.rect(bar_x, y + 1, width, 4, style="F")

    pdf.set_xy(bar_x + BAR_MAX_WIDTH_MM + 4, y)
    pdf.cell(20, 6, f"{pct:.1f}%")
    pdf.set_xy(pdf.l_margin, y + 8)


def build_pdf(meta: dict, stats: dict, together_results: list[dict]) -> bytes:
    """Baut die PDF-Auswertung.

    meta: {a_name, a_tag, b_name, b_tag, cluster, queue_label, generated_at}
    stats: Ergebnis von analysis.aggregate(...)
    together_results: Liste der Match-Ergebnisse mit together=True
    """
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "LoL Duo Analyzer - Auswertung", ln=1)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Erstellt am: {meta['generated_at']}", ln=1)
    pdf.cell(0, 6, f"Spieler A: {meta['a_name']}#{meta['a_tag']}", ln=1)
    pdf.cell(0, 6, f"Spieler B: {meta['b_name']}#{meta['b_tag']}", ln=1)
    pdf.cell(0, 6, f"Cluster: {meta['cluster']} | Queue: {meta['queue_label']}", ln=1)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Kennzahlen", ln=1)
    pdf.set_font("Helvetica", "", 10)
    winrate_together = stats["winrate_together"]
    winrate_apart = stats["winrate_apart"]
    rows = [
        ("Analysierte Spiele (A)", str(stats["total_games"])),
        ("Gemeinsame Spiele mit B", str(stats["games_together"])),
        ("Anteil gemeinsam", f"{stats['share_together_pct']:.1f}%"),
        ("Winrate mit B", f"{winrate_together:.1f}% ({stats['wins_together']}/{stats['games_together']})" if winrate_together is not None else "-"),
        ("Winrate ohne B", f"{winrate_apart:.1f}% ({stats['wins_apart']}/{stats['games_apart']})" if winrate_apart is not None else "-"),
    ]
    for label, value in rows:
        pdf.cell(70, 6, label)
        pdf.cell(0, 6, value, ln=1)
    pdf.ln(4)

    if stats["low_confidence"]:
        pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(
            0,
            5,
            f"Hinweis: Nur {stats['games_together']} gemeinsame(s) Spiel(e) gefunden - "
            f"unter dem Schwellenwert von {MIN_GAMES_FOR_CONFIDENCE} fuer eine statistisch "
            "belastbare Aussage.",
        )
        pdf.ln(2)

    if winrate_together is not None and winrate_apart is not None:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Winrate-Vergleich", ln=1)
        _draw_winrate_bar(pdf, "Mit B", winrate_together)
        _draw_winrate_bar(pdf, "Ohne B", winrate_apart)
        pdf.ln(4)

    if together_results:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, f"Gemeinsame Spiele ({len(together_results)})", ln=1)

        headers = ["Datum", "Queue", "Champ A", "Champ B", "Ergebnis"]
        widths = [35, 20, 40, 40, 25]

        pdf.set_font("Helvetica", "B", 9)
        for header, width in zip(headers, widths):
            pdf.cell(width, 6, header, border=1)
        pdf.ln()

        pdf.set_font("Helvetica", "", 9)
        for r in sorted(together_results, key=lambda r: r["timestamp"], reverse=True):
            pdf.cell(widths[0], 6, r["timestamp"].strftime("%Y-%m-%d %H:%M"), border=1)
            pdf.cell(widths[1], 6, str(r["queue_id"]), border=1)
            pdf.cell(widths[2], 6, r["a_champ"], border=1)
            pdf.cell(widths[3], 6, r["b_champ"] or "-", border=1)
            pdf.cell(widths[4], 6, "Win" if r["win"] else "Loss", border=1)
            pdf.ln()

    return bytes(pdf.output())
