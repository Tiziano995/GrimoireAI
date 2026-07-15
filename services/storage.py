# =============================================================================
# SERVICES/STORAGE.PY — Persistenza di personaggi e campagne
# =============================================================================
# Salva i contenuti generati su disco come file JSON, così non vanno persi alla
# chiusura del programma. Permette di:
#   - Salvare un personaggio e farlo EVOLVERE (level-up) man mano che la storia
#     avanza, ritrovandolo nelle sessioni successive.
#   - Salvare una campagna e riprenderla senza ricominciare da capo.
#
# Struttura su disco:
#   data/saves/characters/<id>.json   (+ <id>.png per il ritratto, opzionale)
#   data/saves/campaigns/<id>.json    (+ <id>.png per la mappa, opzionale)
#
# Ogni file è un involucro con metadati (id, nome, data) + i dati del modello
# Pydantic serializzati. I metadati servono a elencare i salvataggi senza
# caricare l'intero contenuto.
# =============================================================================

import json
import re
import time
from pathlib import Path

from rag.config import PROJECT_ROOT
from schemas.character_sheet import CharacterSheet
from schemas.campaign import Campaign

_SAVES_DIR = PROJECT_ROOT / "data" / "saves"


def _kind_dir(kind: str) -> Path:
    """Cartella dei salvataggi per tipo ('characters' | 'campaigns'); la crea se manca."""
    path = _SAVES_DIR / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def _slug(text: str) -> str:
    """Crea uno slug sicuro per il nome file a partire da un titolo/nome."""
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "senza-nome"


def _new_id(name: str) -> str:
    """ID univoco = slug del nome + timestamp."""
    return f"{_slug(name)}-{int(time.time())}"


# =============================================================================
# SALVATAGGIO GENERICO
# =============================================================================
def _save(kind: str, name: str, subtitle: str, model, item_id: str | None = None) -> str:
    """
    Salva un modello Pydantic come JSON con metadati.
    Se item_id è fornito, SOVRASCRIVE quel salvataggio (utile per il level-up).
    Ritorna l'id del salvataggio.
    """
    item_id = item_id or _new_id(name)
    payload = {
        "id": item_id,
        "name": name,
        "subtitle": subtitle,
        "saved_at": time.strftime("%Y-%m-%d %H:%M"),
        "data": model.model_dump(),
    }
    path = _kind_dir(kind) / f"{item_id}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[STORAGE] Salvato {kind}: {item_id}")
    return item_id


def _list(kind: str) -> list[dict]:
    """Elenca i salvataggi (solo metadati), dal più recente."""
    items = []
    for f in _kind_dir(kind).glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            items.append({
                "id": d["id"], "name": d["name"],
                "subtitle": d.get("subtitle", ""), "saved_at": d.get("saved_at", ""),
            })
        except Exception:
            continue
    return sorted(items, key=lambda x: x.get("saved_at", ""), reverse=True)


def _load_data(kind: str, item_id: str) -> dict:
    """Carica il dizionario 'data' di un salvataggio."""
    path = _kind_dir(kind) / f"{item_id}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["data"]


def _delete(kind: str, item_id: str) -> None:
    """Elimina un salvataggio e l'eventuale immagine associata."""
    (_kind_dir(kind) / f"{item_id}.json").unlink(missing_ok=True)
    (_kind_dir(kind) / f"{item_id}.png").unlink(missing_ok=True)
    print(f"[STORAGE] Eliminato {kind}: {item_id}")


# =============================================================================
# PERSONAGGI
# =============================================================================
def save_character(sheet: CharacterSheet, item_id: str | None = None) -> str:
    """Salva (o aggiorna) una scheda personaggio."""
    subtitle = f"{sheet.race} · {sheet.character_class} · Lv {sheet.level}"
    return _save("characters", sheet.name, subtitle, sheet, item_id)


def list_characters() -> list[dict]:
    """Elenca i personaggi salvati."""
    return _list("characters")


def load_character(item_id: str) -> CharacterSheet:
    """Carica una scheda personaggio salvata."""
    return CharacterSheet.model_validate(_load_data("characters", item_id))


def delete_character(item_id: str) -> None:
    """Elimina un personaggio salvato."""
    _delete("characters", item_id)


# =============================================================================
# CAMPAGNE
# =============================================================================
def save_campaign(campaign: Campaign, item_id: str | None = None) -> str:
    """Salva (o aggiorna) una campagna."""
    subtitle = f"{len(campaign.sessions)} sessioni · {len(campaign.monsters)} mostri"
    return _save("campaigns", campaign.title, subtitle, campaign, item_id)


def list_campaigns() -> list[dict]:
    """Elenca le campagne salvate."""
    return _list("campaigns")


def load_campaign(item_id: str) -> Campaign:
    """Carica una campagna salvata."""
    return Campaign.model_validate(_load_data("campaigns", item_id))


def delete_campaign(item_id: str) -> None:
    """Elimina una campagna salvata."""
    _delete("campaigns", item_id)


# =============================================================================
# IMMAGINI ASSOCIATE (ritratto del PG, mappa della campagna)
# =============================================================================
def save_image(kind: str, item_id: str, image_bytes: bytes) -> None:
    """Salva un'immagine PNG accanto al salvataggio con lo stesso id."""
    (_kind_dir(kind) / f"{item_id}.png").write_bytes(image_bytes)


def load_image(kind: str, item_id: str) -> bytes | None:
    """Carica l'immagine PNG associata a un salvataggio, se esiste."""
    path = _kind_dir(kind) / f"{item_id}.png"
    return path.read_bytes() if path.exists() else None
