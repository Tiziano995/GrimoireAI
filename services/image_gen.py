# =============================================================================
# SERVICES/IMAGE_GEN.PY — Generazione immagini (ritratti e mappe)
# =============================================================================
# Genera i ritratti dei personaggi (PG e NPC) e le mappe per il Dungeon Master.
#
# ARCHITETTURA A BACKEND MULTIPLI (si sceglie nel .env con IMAGE_BACKEND):
#   - "hf_api"  → Hugging Face Inference API (default). Modello FLUX.1-schnell,
#                 gratuito entro i limiti di rate del piano HF. Richiede HF_TOKEN.
#   - "openai"  → API immagini di OpenAI (gpt-image-2 con ripiego gpt-image-1).
#                 Richiede OPENAI_API_KEY (servizio a pagamento).
#   - "local"   → RISERVATO PER IL FUTURO: generazione sul proprio PC con la
#                 libreria diffusers (es. LCM/SDXL su GPU). Oggi solleva un
#                 errore esplicativo; il punto di aggancio è _generate().
#
# CONTRATTO: tutte le funzioni pubbliche restituiscono i BYTE PNG dell'immagine.
# Così le pagine Streamlit (st.image) e storage.save_image lavorano in memoria,
# senza file temporanei da gestire, qualunque sia il backend.
#
# Gli errori vengono tradotti in ImageGenError con messaggi comprensibili
# (es. 429 → "troppe richieste"): il frontend li mostra con st.error.
# =============================================================================

import base64
import io
import urllib.request

from huggingface_hub import InferenceClient
from huggingface_hub.errors import HfHubHTTPError
from openai import OpenAI
from PIL import Image, ImageDraw

from rag.config import settings


class ImageGenError(Exception):
    """Errore di generazione immagine (chiave mancante, modello, rete...)."""


# =============================================================================
# BACKEND "hf_api" — Hugging Face Inference API
# =============================================================================
def _generate_hf(prompt: str, wide: bool, negative_prompt: str | None = None) -> bytes:
    """
    Genera un'immagine con l'Inference API di Hugging Face.

    text_to_image() restituisce una PIL Image: la convertiamo in PNG in memoria
    (io.BytesIO) per rispettare il contratto "bytes" del modulo.

    negative_prompt: cosa evitare, passato come parametro DEDICATO dell'API
    invece che come testo dentro il prompt principale ("no grid, no text...").
    Scriverlo nel prompt positivo diluisce l'attenzione del modello sulla
    descrizione vera e propria — con prompt lunghi/compositi (es. le mappe
    da combattimento) la fedeltà ai dettagli richiesti ne risente.
    """
    if not settings.hf_token:
        raise ImageGenError(
            "HF_TOKEN mancante nel file .env. Crea un token (ruolo Read) su "
            "https://huggingface.co/settings/tokens e aggiungilo al .env."
        )

    client = InferenceClient(model=settings.hf_image_model, token=settings.hf_token)
    # FLUX accetta dimensioni arbitrarie purché divisibili per 16.
    width, height = (1536, 1024) if wide else (1024, 1024)

    try:
        image = client.text_to_image(
            prompt, width=width, height=height, negative_prompt=negative_prompt,
        )
    except HfHubHTTPError as e:
        # Traduciamo i codici HTTP più comuni in messaggi comprensibili.
        status = getattr(getattr(e, "response", None), "status_code", None)
        print(f"[IMAGE_GEN] Inference API HTTP {status}: {e}")
        if status == 429:
            raise ImageGenError(
                "Troppe richieste all'Inference API di Hugging Face: "
                "riprova tra qualche secondo."
            ) from e
        if status == 503:
            raise ImageGenError(
                "Il modello si sta caricando sui server Hugging Face: "
                "riprova tra circa un minuto."
            ) from e
        if status in (401, 403):
            raise ImageGenError(
                "Token Hugging Face non valido o senza permessi: controlla "
                "HF_TOKEN nel file .env."
            ) from e
        if status == 402:
            raise ImageGenError(
                "Crediti mensili gratuiti dell'Inference API di Hugging Face "
                "esauriti. Riprovare al rinnovo mensile, oppure passare "
                "temporaneamente a IMAGE_BACKEND=openai nel file .env."
            ) from e
        raise ImageGenError(f"Errore dall'Inference API (HTTP {status}): {e}") from e
    except Exception as e:
        print(f"[IMAGE_GEN] Inference API: {type(e).__name__}: {e}")
        raise ImageGenError(f"Errore dall'Inference API: {e}") from e

    # PIL Image → byte PNG in memoria.
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


# =============================================================================
# BACKEND "openai" — API immagini di OpenAI (gpt-image-2 / gpt-image-1)
# =============================================================================
# Modello di RIPIEGO: usato automaticamente se quello configurato fallisce.
# Perché gpt-image-1 e non dall-e-3? Sull'account OpenAI in uso i modelli
# dall-e NON esistono più (l'API risponde 400 "model does not exist"): sono
# disponibili solo i modelli della famiglia gpt-image. gpt-image-1 è il
# fratello più semplice/economico di gpt-image-2 ed è un ripiego che esiste
# davvero. (Verificato con client.models.list() sulla key del progetto.)
FALLBACK_MODEL = "gpt-image-1"


def _client() -> OpenAI:
    """Crea il client OpenAI dedicato alle immagini (endpoint ufficiale)."""
    if not settings.openai_api_key:
        raise ImageGenError(
            "OPENAI_API_KEY mancante nel file .env. La generazione di immagini "
            "con IMAGE_BACKEND=openai richiede una chiave OpenAI valida "
            "(servizio a pagamento)."
        )
    # Puntiamo ESPLICITAMENTE all'endpoint ufficiale così la richiesta non
    # viene intercettata da LM Studio.
    return OpenAI(
        base_url="https://api.openai.com/v1",
        api_key=settings.openai_api_key,
    )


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


def _generate_openai(prompt: str, wide: bool) -> bytes:
    """
    Genera un'immagine con l'API OpenAI.

    Strategia:
      1) Prova con il modello configurato nel .env (settings.image_model).
      2) Se fallisce, STAMPA l'errore completo in console (diagnostica) e, se il
         modello non era già il ripiego, riprova col modello di ripiego.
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

        # --- 2) Fallback automatico ------------------------------------------
        # Ha senso solo se il modello configurato non era GIÀ il ripiego.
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

        # Il modello configurato era già il ripiego: nessun altro tentativo.
        raise ImageGenError(f"Errore dall'API immagini ('{primary}'): {e}") from e


# =============================================================================
# DISPATCHER — instrada verso il backend configurato
# =============================================================================
def _generate(prompt: str, wide: bool = False, negative_prompt: str | None = None) -> bytes:
    """
    Genera un'immagine col backend scelto nel .env e ne restituisce i byte PNG.

    negative_prompt è supportato solo dal backend hf_api; l'API immagini di
    OpenAI non ha un parametro equivalente, quindi viene ignorato lì (nessun
    errore: è semplicemente una funzionalità che quel backend non offre).
    """
    backend = settings.image_backend

    if backend == "hf_api":
        return _generate_hf(prompt, wide, negative_prompt=negative_prompt)
    if backend == "openai":
        return _generate_openai(prompt, wide)
    if backend == "local":
        # Punto di aggancio per la generazione locale (diffusers): quando verrà
        # implementata basterà aggiungere qui _generate_local(prompt, wide).
        raise ImageGenError(
            "Il backend 'local' non è ancora implementato: usa IMAGE_BACKEND="
            "hf_api oppure openai nel file .env."
        )
    raise ImageGenError(
        f"IMAGE_BACKEND '{backend}' sconosciuto. Valori validi: hf_api, openai."
    )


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
    """Genera una mappa di ambientazione (regione, atlante) per il Dungeon Master."""
    prompt = (
        f"Top-down fantasy RPG region map of {description}. "
        f"Detailed cartography, hand-drawn fantasy atlas style, parchment colors, "
        f"clear features, no text labels, suitable for tabletop role-playing."
    )
    return _generate(prompt, wide=True)


# =============================================================================
# MAPPA TATTICA DA COMBATTIMENTO — griglia sovrapposta in post-produzione
# =============================================================================
# I modelli di diffusione (FLUX, gpt-image) disegnano male i pattern
# geometrici precisi come una griglia regolare: linee storte, spaziatura
# irregolare. Per una griglia SEMPRE pulita, chiediamo all'AI solo
# l'illustrazione (nessuna griglia nel prompt) e la disegniamo noi sopra con
# Pillow: risultato affidabile e identico stile a ogni mappa.
def _overlay_grid(png_bytes: bytes, cols: int = 20) -> bytes:
    """
    Sovrappone una griglia quadrata regolare a un'immagine PNG.

    Le celle sono quadrate: `cols` fissa il numero di colonne, le righe si
    calcolano di conseguenza in base al rapporto d'aspetto dell'immagine
    (coerente con la convenzione D&D: ogni cella = 5 piedi).
    """
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    width, height = img.size
    cell = width / cols
    rows = round(height / cell)

    # Disegniamo su un layer trasparente separato e lo componiamo sopra:
    # così le linee sono semi-trasparenti e la texture sotto resta visibile,
    # come nelle mappe di riferimento.
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Alta opacità: le mappe di dungeon/interni hanno spesso zone in ombra
    # molto scure, dove linee troppo trasparenti sparirebbero quasi del tutto.
    line_color = (15, 15, 15, 160)
    for c in range(cols + 1):
        x = round(c * cell)
        draw.line([(x, 0), (x, height)], fill=line_color, width=2)
    for r in range(rows + 1):
        y = round(r * cell)
        draw.line([(0, y), (width, y)], fill=line_color, width=2)

    combined = Image.alpha_composite(img, overlay).convert("RGB")
    buf = io.BytesIO()
    combined.save(buf, format="PNG")
    return buf.getvalue()


def generate_battle_map(description: str, grid_cols: int = 20) -> bytes:
    """
    Genera una mappa TATTICA da combattimento: inquadratura ravvicinata e
    ortogonale di un'arena/stanza delimitata (non un paesaggio panoramico),
    con effettiva griglia quadrata per il movimento a caselle.

    La descrizione dell'utente va in testa al prompt e non compete con una
    lista fissa di elementi generici: prompt lunghi e compositi riducono la
    fedeltà ai dettagli richiesti (specialmente su modelli "veloci" come
    FLUX.1-schnell). Solo l'inquadratura (vista dall'alto, area delimitata)
    resta un vincolo fisso, perché è ciò che distingue una battle map da una
    mappa di ambientazione.
    """
    prompt = (
        f"A detailed top-down tactical RPG battle map: {description}. "
        f"Close overhead orthographic view of a single enclosed combat arena "
        f"with clear boundaries (walls or edges) — not a wide landscape. "
        f"Hand-painted cartography style, dramatic lighting, suitable for "
        f"tabletop miniature combat."
    )
    negative_prompt = (
        "grid lines, text, numbers, letters, UI elements, watermark, "
        "wide landscape, blurry, low detail"
    )
    raw = _generate(prompt, wide=False, negative_prompt=negative_prompt)
    return _overlay_grid(raw, cols=grid_cols)


def is_available() -> bool:
    """
    True se il backend configurato ha la sua chiave/token (per mostrare o
    nascondere i pulsanti di generazione nel frontend).
    """
    backend = settings.image_backend
    if backend == "hf_api":
        return bool(settings.hf_token)
    if backend == "openai":
        return bool(settings.openai_api_key)
    return False  # "local" (non implementato) o valore sconosciuto