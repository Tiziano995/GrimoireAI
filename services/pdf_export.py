# =============================================================================
# SERVICES/PDF_EXPORT.PY — Esportazione della scheda personaggio in PDF
# =============================================================================
# Genera un PDF stampabile della scheda con fpdf2. Restituisce i byte (non
# scrive su disco) per usarli con st.download_button().
#
# NOTA FONT: i font core di fpdf2 usano la codifica Latin-1, che non supporta
# tutti i caratteri Unicode. Ripuliamo il testo sostituendo i caratteri non
# compatibili, così l'export non va in errore con accenti e simboli.
# =============================================================================

from fpdf import FPDF

from schemas.character_sheet import CharacterSheet


def _clean(text: str) -> str:
    """Rende il testo compatibile con la codifica Latin-1 dei font core."""
    if not text:
        return ""
    repl = {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'",
            "…": "...", "•": "-", "·": "-", "→": "->", "⬆": "^"}
    for a, b in repl.items():
        text = text.replace(a, b)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class _SheetPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "", 9)
        self.set_text_color(150, 100, 50)
        self.cell(0, 8, _clean("GrimoireAI — Scheda Personaggio"), align="C")
        self.ln(6)
        self.set_text_color(0, 0, 0)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 8, _clean(f"Pagina {self.page_no()}"), align="C")


def _section(pdf: _SheetPDF, title: str) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_fill_color(200, 170, 120)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _clean(f"  {title}"), fill=True)
    pdf.ln(9)


def _para(pdf: _SheetPDF, text: str, size: int = 9, bold: bool = False) -> None:
    """Scrive un paragrafo a tutta larghezza, resettando la X a sinistra.
    Evita l'errore 'Not enough horizontal space' di fpdf2."""
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.multi_cell(pdf.epw, 5 if size <= 9 else 6, _clean(text))


def character_to_pdf(sheet: CharacterSheet) -> bytes:
    """Genera il PDF della scheda e ne restituisce i byte."""
    pdf = _SheetPDF()
    pdf.add_page()

    # Titolo
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 12, _clean(sheet.name), align="C")
    pdf.ln(9)
    pdf.set_font("Helvetica", "", 12)
    sub = f"{sheet.race} - {sheet.character_class}"
    if sheet.subclass:
        sub += f" ({sheet.subclass})"
    sub += f" - Liv {sheet.level}"
    if sheet.alignment:
        sub += f" - {sheet.alignment}"
    pdf.cell(0, 8, _clean(sub), align="C")
    pdf.ln(12)

    # Caratteristiche
    _section(pdf, "CARATTERISTICHE")
    ab = sheet.abilities
    stats = [("FOR", ab.strength), ("DES", ab.dexterity), ("COS", ab.constitution),
             ("INT", ab.intelligence), ("SAG", ab.wisdom), ("CAR", ab.charisma)]
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 11)
    for name, val in stats:
        mod = (val - 10) // 2
        sign = "+" if mod >= 0 else ""
        pdf.cell(30, 9, _clean(f"{name} {val} ({sign}{mod})"), border=1, align="C")
    pdf.ln(13)

    # Capacità di classe
    if sheet.class_features:
        _section(pdf, "CAPACITA DI CLASSE")
        for f in sheet.class_features:
            _para(pdf, f.name, size=10, bold=True)
            _para(pdf, f.description, size=9)
            pdf.ln(1)

    # Tratti razziali
    if sheet.racial_traits:
        _section(pdf, "TRATTI RAZZIALI")
        for tr in sheet.racial_traits:
            _para(pdf, tr.name, size=10, bold=True)
            _para(pdf, tr.description, size=9)
            pdf.ln(1)

    # Competenze / Abilità / Equipaggiamento
    if sheet.proficiencies:
        _section(pdf, "COMPETENZE")
        _para(pdf, " - ".join(sheet.proficiencies), size=9)
    if sheet.skills:
        _para(pdf, "Abilita: " + " - ".join(sheet.skills), size=9)
    if sheet.equipment:
        _para(pdf, "Equipaggiamento: " + " - ".join(sheet.equipment), size=9)

    # Incantesimi
    if sheet.spells:
        _section(pdf, "INCANTESIMI")
        for sp in sheet.spells:
            lvl = "Trucchetto" if sp.level == 0 else f"Liv {sp.level}"
            _para(pdf, f"{sp.name} [{lvl}]", size=10, bold=True)
            _para(pdf, sp.description, size=9)
            pdf.ln(1)

    # Storia
    if sheet.backstory:
        _section(pdf, "STORIA")
        _para(pdf, sheet.backstory, size=10)

    return bytes(pdf.output())
