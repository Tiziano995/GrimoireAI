# =============================================================================
# DATA/LOADER.PY — Caricatore dei dati di gioco (JSON)
# =============================================================================
# Questo modulo è il PONTE tra i file JSON (classi, razze, sottoclassi,
# allineamenti) e il resto del programma. Senza di esso, ogni service dovrebbe
# riaprire e interpretare i JSON a mano.
#
# Cosa offre:
#   - Liste tradotte per i menu a tendina (classi, razze, allineamenti).
#   - Risoluzione dei nomi: "Mago", "wizard", "Wizard" → id canonico "wizard".
#   - La PROGRESSIONE esatta di una classe a un dato livello (feature + magia):
#     è il dato preciso che iniettiamo nel prompt per evitare che l'AI inventi.
#
# I JSON vengono letti UNA volta e tenuti in cache (lru_cache).
# =============================================================================

import json
from functools import lru_cache

from rag.config import settings

# Lingua di ripiego se una traduzione manca.
_FALLBACK_LANG = "en"


# =============================================================================
# CARICAMENTO GREZZO DEI FILE JSON (in cache)
# =============================================================================
def _dnd5e_dir():
    """Cartella dei dati D&D 5e."""
    return settings.data_systems_path / "dnd5e"


@lru_cache(maxsize=None)
def _load_json(filename: str) -> dict:
    """Legge e mette in cache un file JSON della cartella dnd5e."""
    path = _dnd5e_dir() / filename
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _classes_data() -> dict:
    return _load_json("classes.json")


def _races_data() -> dict:
    return _load_json("races.json")


def _subclasses_data() -> dict:
    return _load_json("subclasses.json")


def _alignments_data() -> dict:
    return _load_json("alignments.json")


# =============================================================================
# HELPER DI TRADUZIONE
# =============================================================================
# Le lingue dell'interfaccia (chiave UI) mappate ai codici usati nei JSON.
_LANG_CODES = {
    "Italiano": "it",
    "English": "en",
    "Español": "es",
    "Français": "fr",
    "Deutsch": "de",
}


def lang_code(ui_language: str) -> str:
    """Converte il nome lingua dell'interfaccia nel codice JSON (es. 'Italiano' → 'it')."""
    return _LANG_CODES.get(ui_language, _FALLBACK_LANG)


def _translate(name_dict: dict, code: str) -> str:
    """Estrae la traduzione giusta da un dict {lang: testo}, con ripiego su EN."""
    return name_dict.get(code) or name_dict.get(_FALLBACK_LANG) or next(iter(name_dict.values()), "")


# =============================================================================
# CLASSI
# =============================================================================
def get_class_ids() -> list[str]:
    """Lista degli id canonici delle classi (es. ['barbarian', 'bard', ...])."""
    return list(_classes_data()["classes"].keys())


def get_class_names(ui_language: str) -> list[str]:
    """Lista dei nomi delle classi tradotti, per i menu a tendina."""
    code = lang_code(ui_language)
    classes = _classes_data()["classes"]
    return [_translate(c["name"], code) for c in classes.values()]


@lru_cache(maxsize=None)
def _build_class_name_index() -> dict[str, str]:
    """
    Indice nome→id: mappa OGNI nome tradotto (in qualsiasi lingua) e l'id stesso
    verso l'id canonico. Permette di risolvere 'Mago', 'wizard', 'Magicien' → 'wizard'.
    """
    index: dict[str, str] = {}
    for class_id, data in _classes_data()["classes"].items():
        index[class_id.lower()] = class_id
        for translated in data["name"].values():
            index[translated.lower()] = class_id
    return index


def resolve_class_id(name_or_id: str) -> str | None:
    """Risolve un nome di classe (in qualsiasi lingua) verso l'id canonico."""
    if not name_or_id:
        return None
    return _build_class_name_index().get(name_or_id.lower().strip())


def get_class(name_or_id: str) -> dict | None:
    """Ritorna il dict completo di una classe dato il nome o l'id."""
    class_id = resolve_class_id(name_or_id)
    if class_id is None:
        return None
    return _classes_data()["classes"][class_id]


# =============================================================================
# RAZZE
# =============================================================================
def get_race_names(ui_language: str) -> list[str]:
    """Lista dei nomi delle razze tradotti, per i menu a tendina."""
    code = lang_code(ui_language)
    races = _races_data()["races"]
    return [_translate(r["name"], code) for r in races.values()]


@lru_cache(maxsize=None)
def _build_race_name_index() -> dict[str, str]:
    """Indice nome→id per le razze (in tutte le lingue)."""
    index: dict[str, str] = {}
    for race_id, data in _races_data()["races"].items():
        index[race_id.lower()] = race_id
        for translated in data["name"].values():
            index[translated.lower()] = race_id
    return index


def resolve_race_id(name_or_id: str) -> str | None:
    """Risolve un nome di razza (in qualsiasi lingua) verso l'id canonico."""
    if not name_or_id:
        return None
    return _build_race_name_index().get(name_or_id.lower().strip())


def get_race(name_or_id: str) -> dict | None:
    """Ritorna il dict completo di una razza dato il nome o l'id."""
    race_id = resolve_race_id(name_or_id)
    if race_id is None:
        return None
    return _races_data()["races"][race_id]


# =============================================================================
# SOTTOCLASSI
# =============================================================================
def get_subclasses(name_or_id: str) -> list[str]:
    """Lista delle sottoclassi disponibili per una classe (nomi in inglese)."""
    class_id = resolve_class_id(name_or_id)
    if class_id is None:
        return []
    return _subclasses_data()["subclasses"].get(class_id, [])


def subclass_level(name_or_id: str) -> int:
    """Livello a cui una classe sceglie la sottoclasse (default 3 se ignoto)."""
    class_id = resolve_class_id(name_or_id)
    if class_id is None:
        return 3
    return _subclasses_data()["available_at_level"].get(class_id, 3)


# =============================================================================
# ALLINEAMENTI
# =============================================================================
def get_alignments(ui_language: str) -> list[dict]:
    """
    Lista degli allineamenti per il menu, ognuno: {code, name, description}
    già tradotti nella lingua richiesta.
    """
    code = lang_code(ui_language)
    out = []
    for a in _alignments_data()["alignments"]:
        out.append({
            "code": a["code"],
            "name": _translate(a["name"], code),
            "description": _translate(a["description"], code),
        })
    return out


# =============================================================================
# PROGRESSIONE DI CLASSE — il dato preciso da iniettare nel prompt
# =============================================================================
def get_class_features(name_or_id: str, level: int) -> list[str]:
    """
    Lista cumulativa di TUTTE le feature di classe dal livello 1 al livello dato.
    """
    cls = get_class(name_or_id)
    if cls is None:
        return []
    features: list[str] = []
    by_level = cls.get("features_by_level", {})
    for lvl in range(1, min(level, 20) + 1):
        features.extend(by_level.get(str(lvl), []))
    return [f for f in features if f]


def _slot_table(table_name: str) -> list:
    """Ritorna la tabella slot richiesta (full_caster, half_caster, warlock_pact)."""
    return _classes_data()["spell_tables"][table_name]


def get_spellcasting_summary(name_or_id: str, level: int) -> dict | None:
    """
    Calcola il quadro magico esatto di una classe a un dato livello.

    Returns:
        None se la classe non è incantatrice. Altrimenti un dict con:
          - type: "full" | "half" | "pact"
          - ability: caratteristica da incantatore
          - cantrips_known: int | None
          - spells_known: int | None  (None se la classe "prepara")
          - prepares: bool
          - prepare_formula: str | None
          - slots: list[int]  (slot per livello, indice 0 = livello 1)
          - max_spell_level: int
          - pact: dict | None  (solo per il Warlock: slots/slot_level/invocations)
    """
    cls = get_class(name_or_id)
    if cls is None:
        return None
    sc = cls.get("spellcasting")
    if not sc:
        return None

    idx = min(level, 20) - 1  # 0-based
    table = _slot_table(sc["slot_table"])
    entry = table[idx]

    summary: dict = {
        "type": sc["type"],
        "ability": sc.get("ability", ""),
        "cantrips_known": _at(sc.get("cantrips_known"), idx),
        "spells_known": _at(sc.get("spells_known"), idx),
        "prepares": sc.get("prepares", False),
        "prepare_formula": sc.get("prepare_formula"),
        "pact": None,
        "slots": [],
        "max_spell_level": 0,
    }

    if sc["type"] == "pact":
        # Warlock: entry è {slots, slot_level, invocations}
        if entry:
            summary["pact"] = entry
            summary["max_spell_level"] = entry["slot_level"]
    else:
        # Full/half caster: entry è una lista di slot per livello di incantesimo
        if entry:
            summary["slots"] = entry
            summary["max_spell_level"] = _max_level_from_slots(entry)

    return summary


def _at(arr, idx):
    """Ritorna arr[idx] se arr è una lista valida, altrimenti None."""
    if isinstance(arr, list) and 0 <= idx < len(arr):
        return arr[idx]
    return None


def _max_level_from_slots(slots: list[int]) -> int:
    """Livello di incantesimo più alto disponibile data la lista di slot."""
    for i in range(len(slots) - 1, -1, -1):
        if slots[i] > 0:
            return i + 1
    return 0


def get_resources_at(name_or_id: str, level: int) -> dict:
    """
    Risorse specifiche della classe al dato livello (Rage, Ki, Sneak Attack...).
    Ritorna un dict {nome_risorsa: valore_al_livello}.
    """
    cls = get_class(name_or_id)
    if cls is None:
        return {}
    resources = cls.get("resources", {})
    idx = min(level, 20) - 1
    out = {}
    for key, arr in resources.items():
        val = _at(arr, idx)
        if val is not None:
            out[key] = val
    return out
