# =============================================================================
# SERVICES/STRUCTURED.PY — Motore di generazione validata (JSON → Pydantic)
# =============================================================================
# I modelli locali (qwen3 e simili) non sempre rispettano alla lettera uno
# schema. Possono: avvolgere il JSON in ```code fence```, metterlo in una chiave
# extra ({"CharacterSheet": {...}}), oppure — qwen3 in particolare — anteporre
# un lungo blocco di ragionamento <think>...</think> che rompe il parsing.
#
# Questo modulo rende la generazione ROBUSTA:
#   1. Disattiva il ragionamento di qwen3 con il token /no_think.
#   2. Chiede SOLO un oggetto JSON conforme allo schema.
#   3. Ripulisce la risposta (blocchi <think>, fence markdown, wrapper).
#   4. Valida con Pydantic; se fallisce, riprova mostrando l'errore all'LLM.
# =============================================================================

import json
import re
import types
from typing import TypeVar, Union, get_args, get_origin

from pydantic import BaseModel, ValidationError

from rag.llm import get_llm

T = TypeVar("T", bound=BaseModel)

# Quante volte ritentare se la validazione fallisce.
_MAX_ATTEMPTS = 3

# Tetto massimo di token in output. Alto di proposito: i modelli "reasoning"
# (qwen3) consumano molti token a ragionare PRIMA di produrre il JSON. Con poco
# budget esauriscono i token durante il ragionamento e restituiscono content
# vuoto. Serve spazio per ragionamento + JSON completo.
_MAX_TOKENS = 8000

# Token soft di Qwen3 per disattivare il ragionamento su questo turno.
_NO_THINK = "/no_think"


def _type_label(annotation) -> str:
    """Etichetta breve per i tipi semplici."""
    if annotation is str:
        return "stringa"
    if annotation is int:
        return "numero intero"
    if annotation is float:
        return "numero"
    if annotation is bool:
        return "true o false"
    return "valore"


def _field_template(annotation, description: str):
    """Costruisce il segnaposto per un singolo campo (ricorsivo su modelli/liste)."""
    origin = get_origin(annotation)
    args = get_args(annotation)

    # Optional / Union (es. "str | None"): usa il primo tipo non-None
    if origin is Union or origin is types.UnionType:
        non_none = [a for a in args if a is not type(None)]
        if non_none:
            return _field_template(non_none[0], description)

    # Modello Pydantic annidato → ricorsione
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return _model_template(annotation)

    # Lista → mostra un elemento di esempio
    if origin is list:
        inner = args[0] if args else str
        return [_field_template(inner, "")]

    # Dizionario libero (es. stat_block)
    if origin is dict:
        return {"...": "..."}

    # Tipo semplice → segnaposto con descrizione
    label = _type_label(annotation)
    return f"<{label}: {description}>" if description else f"<{label}>"


def _model_template(model: type[BaseModel]) -> dict:
    """Costruisce un dizionario-modello con valori segnaposto per ogni campo."""
    out = {}
    for name, field in model.model_fields.items():
        out[name] = _field_template(field.annotation, field.description or "")
    return out


def _schema_hint(schema: type[BaseModel]) -> str:
    """
    Genera un MODELLO DA COMPILARE (non lo schema formale): un JSON con gli stessi
    campi dell'output atteso, ma con valori segnaposto descrittivi. I modelli
    piccoli lo compilano invece di ricopiarlo, evitando di restituire lo schema.
    """
    return json.dumps(_model_template(schema), ensure_ascii=False, indent=2)


def _strip_thinking(text: str) -> str:
    """
    Rimuove i blocchi di ragionamento <think>...</think> dei modelli qwen3/R1.
    Gestisce anche il blocco aperto e non chiuso (risposta troncata mentre
    il modello stava ancora "pensando").
    """
    if not text:
        return text
    # Blocchi chiusi <think>...</think>
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # Eventuale <think> rimasto aperto
    lower = text.lower()
    if "<think>" in lower:
        close = lower.rfind("</think>")
        if close != -1:
            text = text[close + len("</think>"):]
        else:
            text = text[:lower.find("<think>")]
    return text.strip()


def _extract_json(text: str) -> str:
    """Estrae il blocco JSON dalla risposta, dopo aver tolto il ragionamento."""
    text = _strip_thinking(text)
    # 1) Blocco markdown ```json ... ``` (greedy: dalla prima { all'ultima })
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        return fence.group(1)
    # 2) Dalla prima '{' all'ultima '}'
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    return text


def _unwrap_single_key(data: dict, schema: type[BaseModel]) -> dict:
    """
    Se l'LLM avvolge l'output in una sola chiave (es. {"CharacterSheet": {...}})
    e quella chiave non è un campo dello schema, la rimuove.
    """
    if len(data) == 1:
        only_key = next(iter(data))
        if only_key not in schema.model_fields and isinstance(data[only_key], dict):
            return data[only_key]
    return data


def generate_structured(
    instruction: str,
    schema: type[T],
    context: str = "",
    language: str = "Italiano",
) -> T:
    """
    Genera un oggetto validato del tipo `schema` a partire da un'istruzione.

    Raises:
        ValueError se dopo tutti i tentativi l'output non è valido (il messaggio
        include un estratto della risposta del modello per la diagnosi).
    """
    # max_tokens elevato per non troncare le schede lunghe.
    llm = get_llm().bind(max_tokens=_MAX_TOKENS)
    schema_hint = _schema_hint(schema)

    context_block = (
        f"\n\nCONTESTO DAI MANUALI (usa queste informazioni come fonte):\n{context}\n"
        if context.strip() else ""
    )

    base_prompt = (
        f"{instruction}\n"
        f"{context_block}\n"
        f"COMPILA questo modello JSON sostituendo OGNI segnaposto <...> con un "
        f"valore reale e concreto:\n{schema_hint}\n\n"
        f"REGOLE OUTPUT:\n"
        f"- Restituisci SOLO il JSON compilato, senza testo prima o dopo, senza ```.\n"
        f"- Inizia la risposta direttamente con '{{'.\n"
        f"- Genera VALORI REALI, non ripetere il modello: NON includere 'properties', "
        f"'title', 'type', '$defs' né i segnaposto <...>.\n"
        f"- Usa esattamente i nomi dei campi mostrati.\n"
        f"- Le descrizioni testuali devono essere in {language}.\n"
        f"{_NO_THINK}"  # disattiva il ragionamento di qwen3
    )

    last_error = ""
    last_raw = ""
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        prompt = base_prompt
        if last_error:
            prompt = (
                f"{base_prompt}\n\nIL TENTATIVO PRECEDENTE HA PRODOTTO QUESTO ERRORE:\n"
                f"{last_error}\nRigenera il JSON completo e corretto. {_NO_THINK}"
            )

        response = llm.invoke(prompt)
        last_raw = response.content if hasattr(response, "content") else str(response)

        try:
            json_str = _extract_json(last_raw)
            if not json_str.strip():
                raise json.JSONDecodeError("risposta vuota dopo la pulizia", "", 0)
            data = json.loads(json_str)
            if isinstance(data, dict):
                data = _unwrap_single_key(data, schema)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as e:
            last_error = str(e)[:800]
            print(f"[STRUCTURED] Tentativo {attempt}/{_MAX_ATTEMPTS} fallito: {last_error[:150]}")
            print(f"[STRUCTURED] Risposta grezza (primi 300 char): {last_raw[:300]!r}")

    # Messaggio d'errore con un estratto della risposta, utile per capire il problema.
    snippet = last_raw[:200].replace("\n", " ") if last_raw else "(risposta vuota)"
    raise ValueError(
        f"Generazione fallita dopo {_MAX_ATTEMPTS} tentativi. "
        f"Ultimo errore: {last_error[:200]} | Il modello ha risposto: {snippet}"
    )
