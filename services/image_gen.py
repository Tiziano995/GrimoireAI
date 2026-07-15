# =============================================================================
# SERVICES/IMAGE_GEN.PY — Generazione immagini (ritratti e mappe) via OpenAI
# =============================================================================
# Usa l'API immagini di OpenAI per generare:
#   - Ritratti di personaggi (PG e NPC)
#   - Mappe fantasy per il Dungeon Master
#
# Il modello si imposta nel .env con IMAGE_MODEL. Supportati:
#   - gpt-image-2 / gpt-image-1  → restituiscono l'immagine in base64 (b64_json)
#   - dall-e-3                   → restituisce un URL da scaricare
# Il codice gestisce entrambi i formati di risposta.
#
# Pattern (come dalla documentazione OpenAI):
#   resp = client.images.generate(model=..., prompt=...)
#   img_bytes = base64.b64decode(resp.data[0].b64_json)
#
# IMPORTANTE: serve una OPENAI_API_KEY valida nel .env (servizio a pagamento).
# I modelli gpt-image richiedono un'organizzazione OpenAI VERIFICATA.
# Puntiamo ESPLICITAMENTE a https://api.openai.com/v1 così la richiesta non
# viene intercettata da LM Studio. Le funzioni restituiscono i BYTE PNG.
# =============================================================================

import base64
import urllib.request

from openai import OpenAI

from rag.config import settings


class ImageGenError(Exception):
    """Errore di generazione immagine (chiave mancante, modello, rete...)."""


def _client() -> OpenAI:
    """Crea il client OpenAI dedicato alle immagini (endpoint ufficiale)."""
    if not settings.openai_api_key:
        raise ImageGenError(
            "OPENAI_API_KEY mancante nel file .env. La generazione di immagini "
            "richiede una chiave OpenAI valida (servizio a pagamento)."
        )
    return OpenAI(
        base_url="https://api.openai.com/v1",
        api_key=settings.openai_api_key,
    )


# Modello di RIPIEGO: usato automaticamente se quello configurato fallisce.
# Perché gpt-image-1 e non dall-e-3? Sull'account OpenAI in uso i modelli
# dall-e NON esistono più (l'API risponde 400 "model does not exist"): sono
# disponibili solo i modelli della famiglia gpt-image. gpt-image-1 è il
# fratello più semplice/economico di gpt-image-2 ed è un ripiego che esiste
# davvero. (Verificato con client.models.list() sulla key del progetto.)
FALLBACK_MODEL = "gpt-image-1"


def _map_size(model: str, wide: bool) -> str:
    """Sceglie una dimensione supportata dal modello indicato.

    Nota: riceve il `model` come parametro (e non lo legge da settings) perché
    durante il fallback dobbiamo calcolare la size del modello di ripiego, che
    può essere diverso da quello configurato nel .env.
    """
    if wide:
        # gpt-image-* e dall-e-3 hanno formati panoramici diversi.
        return "1536x1024" if "gpt-image" in model else "1792x1024"
    return "1024x1024"


def _call_model(client: OpenAI, model: str, prompt: str, wide: bool):
    """Esegue la chiamata all'API immagini per UN singolo modello.

    Prima prova con la `size` richiesta; se il modello non la accetta, riprova
    senza (usando il formato di default). Restituisce l'oggetto risposta grezzo.
    Se entrambi i tentativi falliscono, l'eccezione viene propagata al chiamante
    che deciderà se attivare il fallback.
    """
    def _call(with_size: bool):
        kwargs = {"model": model, "prompt": prompt, "n": 1}
        if with_size:
            kwargs["size"] = _map_size(model, wide)
        return client.images.generate(**kwargs)

    try:
        return _call(with_size=True)
    except Exception as e:
        # Può essere solo la size non supportata: riprova senza prima di
        # arrenderci. Stampiamo comunque l'errore per non nasconderlo.
        print(f"[IMAGE_GEN] '{model}' 1o tentativo fallito "
              f"({type(e).__name__}: {e}) -> riprovo senza 'size'.")
        return _call(with_size=False)


def _extract_bytes(resp) -> bytes:
    """Estrae i byte PNG dalla risposta (base64 per gpt-image, URL per dall-e-3)."""
    data = resp.data[0]
    b64 = getattr(data, "b64_json", None)
    if b64:
        return base64.b64decode(b64)
    url = getattr(data, "url", None)
    if url:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    raise ImageGenError("Risposta API immagini senza dati utilizzabili.")


def _generate(prompt: str, wide: bool = False) -> bytes:
    """Genera un'immagine e ne restituisce i byte PNG.

    Strategia:
      1) Prova con il modello configurato nel .env (settings.image_model).
      2) Se fallisce, STAMPA l'errore completo in console (diagnostica) e, se il
         modello non era già dall-e-3, riprova col modello di ripiego.
      3) Se anche il ripiego fallisce, solleva ImageGenError con il dettaglio.
    """
    client = _client()
    primary = settings.image_model

    # --- 1) Tentativo con il modello configurato -----------------------------
    try:
        resp = _call_model(client, primary, prompt, wide)
        return _extract_bytes(resp)
    except Exception as e:
        # Stampa in console l'errore COMPLETO (tipo + messaggio) per capire la
        # causa reale (es. 403 org non verificata, chiave errata, rete...).
        print(f"[IMAGE_GEN] Errore con il modello '{primary}': "
              f"{type(e).__name__}: {e}")

        # --- 2) Fallback automatico su dall-e-3 ------------------------------
        # Ha senso solo se il modello configurato non era GIÀ dall-e-3.
        if primary != FALLBACK_MODEL:
            print(f"[IMAGE_GEN] Provo il modello di ripiego '{FALLBACK_MODEL}'...")
            try:
                resp = _call_model(client, FALLBACK_MODEL, prompt, wide)
                print(f"[IMAGE_GEN] Ripiego '{FALLBACK_MODEL}' riuscito.")
                return _extract_bytes(resp)
            except Exception as e2:
                print(f"[IMAGE_GEN] Anche il ripiego '{FALLBACK_MODEL}' è "
                      f"fallito: {type(e2).__name__}: {e2}")
                raise ImageGenError(
                    f"Generazione immagine fallita sia con '{primary}' sia con "
                    f"'{FALLBACK_MODEL}'. Ultimo errore: {e2}"
                ) from e2

        # Il modello configurato era già dall-e-3: nessun ripiego possibile.
        raise ImageGenError(f"Errore dall'API immagini ('{primary}'): {e}") from e


# =============================================================================
# FUNZIONI PUBBLICHE
# =============================================================================
def generate_portrait(description: str) -> bytes:
    """Genera il ritratto di un personaggio (PG o NPC)."""
    prompt = (
        f"Fantasy character portrait, head and shoulders, of {description}. "
        f"Painterly digital art, dramatic lighting, highly detailed, "
        f"tabletop RPG style, no text, no frame."
    )
    return _generate(prompt, wide=False)


def generate_map(description: str) -> bytes:
    """Genera una mappa fantasy per il Dungeon Master."""
    prompt = (
        f"Top-down fantasy RPG battle map / region map of {description}. "
        f"Detailed cartography, hand-drawn fantasy atlas style, parchment colors, "
        f"clear features, no text labels, suitable for tabletop role-playing."
    )
    return _generate(prompt, wide=True)


def is_available() -> bool:
    """True se è configurata una chiave OpenAI (per mostrare/nascondere i pulsanti)."""
    return bool(settings.openai_api_key)
