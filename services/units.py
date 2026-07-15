# =============================================================================
# SERVICES/UNITS.PY — Sistema di unità di misura (imperiale / metrico)
# =============================================================================
# D&D 5e usa unità imperiali (piedi, libbre). Per i giocatori europei è più
# comodo il sistema metrico (metri, chilogrammi). Questo modulo offre:
#
#   1. Funzioni di conversione pure (feet→metri, libbre→kg).
#   2. unit_instruction(): il testo da iniettare nel prompt così che l'AI
#      generi i contenuti DIRETTAMENTE nell'unità scelta (approccio primario,
#      evita conversioni fragili dopo).
#   3. convert_text() / convert_stat_block(): rete di sicurezza che converte
#      le unità imperiali eventualmente rimaste nei contenuti già generati.
#
# Valori canonici del sistema: "imperial" | "metric".
# =============================================================================

import re

# --- Fattori di conversione ---
# Distanze: usiamo la convenzione di gioco D&D (5 piedi = 1,5 m → 0,3 m/piede)
# invece del fattore letterale 0,3048. Dà numeri tondi adatti alla griglia
# (30 ft = 9 m, 60 ft = 18 m), come nei manuali D&D in versione metrica.
FEET_TO_METERS = 0.3
# Pesi: fattore reale (le libbre non sono legate alla griglia di gioco).
POUNDS_TO_KG = 0.45359237


# =============================================================================
# CONVERSIONI NUMERICHE
# =============================================================================
def feet_to_meters(feet: float) -> float:
    """Converte piedi in metri secondo la convenzione D&D (arrotondato a 1 decimale)."""
    return round(feet * FEET_TO_METERS, 1)


def pounds_to_kg(pounds: float) -> float:
    """Converte libbre in chilogrammi (arrotondato a 1 decimale)."""
    return round(pounds * POUNDS_TO_KG, 1)


# =============================================================================
# ISTRUZIONE PER IL PROMPT (approccio primario)
# =============================================================================
def unit_instruction(unit_system: str) -> str:
    """
    Restituisce l'istruzione da aggiungere al prompt di generazione.
    Per 'imperial' ritorna stringa vuota (è il default dei manuali D&D).
    """
    if unit_system == "metric":
        return (
            "UNITÀ DI MISURA: usa SEMPRE il sistema METRICO. "
            "Esprimi distanze, gittate e velocità in metri (m) — NON in piedi/feet. "
            "Esprimi i pesi in chilogrammi (kg) — NON in libbre/pounds. "
            "Converti con buon senso: circa 1,5 m ogni 5 piedi, circa 0,45 kg per libbra "
            "(es. 30 feet → 9 m; 60 feet → 18 m; 10 lb → 4,5 kg)."
        )
    return ""


# =============================================================================
# CONVERSIONE DEL TESTO GIÀ GENERATO (rete di sicurezza)
# =============================================================================
# Riconosce numeri seguiti da unità imperiali, anche con trattino
# (es. "20-foot radius", "150 feet", "30 ft.", "10 lbs").
_FEET_RE = re.compile(r"(\d+(?:[.,]\d+)?)[\s\-]*(?:feet|foot|ft\.?)\b", re.IGNORECASE)
_POUND_RE = re.compile(r"(\d+(?:[.,]\d+)?)[\s\-]*(?:pounds|pound|lbs?\.?)\b", re.IGNORECASE)


def convert_text(text: str, unit_system: str) -> str:
    """
    Converte le unità imperiali in metriche in un testo libero.
    Usato come rete di sicurezza se l'AI lascia piedi/libbre nonostante il prompt.
    Per 'imperial' restituisce il testo invariato.
    """
    if unit_system != "metric" or not text:
        return text

    def _ft(match: re.Match) -> str:
        value = float(match.group(1).replace(",", "."))
        return f"{feet_to_meters(value):g} m"

    def _lb(match: re.Match) -> str:
        value = float(match.group(1).replace(",", "."))
        return f"{pounds_to_kg(value):g} kg"

    text = _FEET_RE.sub(_ft, text)
    text = _POUND_RE.sub(_lb, text)
    return text


def convert_stat_block(stat_block: dict) -> None:
    """
    Converte in metrico i valori TESTUALI di un blocco statistiche (in-place).

    stat_block è un dict flessibile generato dall'LLM: alcune voci sono numeri
    (hp, ac), altre stringhe con unità imperiali (speed "30 ft."). Convertiamo
    solo le stringhe; le liste di dict (es. 'actions') vengono attraversate
    ricorsivamente perché anche le azioni contengono gittate in piedi.
    """
    for key, value in stat_block.items():
        if isinstance(value, str):
            stat_block[key] = convert_text(value, "metric")
        elif isinstance(value, dict):
            convert_stat_block(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    convert_stat_block(item)
