# =============================================================================
# RAG/CONFIG.PY — Lettura tipizzata della configurazione (.env)
# =============================================================================
# Perché un modulo dedicato e non leggere os.environ ovunque?
# - Centralizza TUTTE le impostazioni in un unico punto.
# - pydantic-settings valida i tipi (es. CHUNK_SIZE deve essere un intero).
# - Espone un oggetto `settings` già pronto, importabile da qualsiasi modulo.
#
# Le impostazioni vengono lette dal file .env nella radice del progetto.
# I valori di default qui sotto si applicano se una variabile manca nel .env.
# =============================================================================

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Radice del progetto = cartella che contiene questo file, due livelli sopra.
# (rag/config.py → rag/ → radice progetto)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Tutte le impostazioni di GrimoireAI, lette dal file .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignora variabili extra nel .env senza lanciare errori
    )

    # --- Backend LLM ---
    llm_backend: str = Field(default="lmstudio")          # "lmstudio" | "openai"
    lm_studio_base_url: str = Field(default="http://localhost:1234/v1")
    llm_model: str = Field(default="qwen3-9b")
    llm_temperature: float = Field(default=0.7)

    # --- Immagini (ritratti e mappe) ---
    # Backend di generazione: "hf_api" (Hugging Face Inference API, default),
    # "openai" (gpt-image via chiave OpenAI). "local" è riservato per il futuro
    # (generazione con diffusers sul proprio PC).
    image_backend: str = Field(default="hf_api")

    # Hugging Face: token da https://huggingface.co/settings/tokens (ruolo Read)
    # e modello text-to-image dell'Inference API.
    hf_token: str = Field(default="")
    hf_image_model: str = Field(default="black-forest-labs/FLUX.1-schnell")

    # OpenAI (usato solo se IMAGE_BACKEND=openai).
    openai_api_key: str = Field(default="")
    image_model: str = Field(default="gpt-image-2")

    # --- Embeddings ---
    embedding_model: str = Field(default="BAAI/bge-m3")
    embedding_device: str = Field(default="cuda")         # "cuda" | "cpu"

    # --- Vectorstore e manuali ---
    vectorstore_dir: str = Field(default="data/vectorstores")
    srd_manual_dir: str = Field(default="data/manuals/srd")

    # --- Suddivisione documenti ---
    chunk_size: int = Field(default=800)
    chunk_overlap: int = Field(default=150)
    retrieval_k: int = Field(default=5)

    # -------------------------------------------------------------------------
    # Percorsi assoluti derivati (comodità per gli altri moduli)
    # -------------------------------------------------------------------------
    @property
    def vectorstore_path(self) -> Path:
        """Percorso assoluto della cartella dei database vettoriali."""
        return PROJECT_ROOT / self.vectorstore_dir

    @property
    def srd_manual_path(self) -> Path:
        """Percorso assoluto della cartella del manuale SRD di base."""
        return PROJECT_ROOT / self.srd_manual_dir

    @property
    def data_systems_path(self) -> Path:
        """Percorso assoluto della cartella dei dati di gioco (JSON)."""
        return PROJECT_ROOT / "data" / "systems"


# Istanza unica condivisa da tutto il programma.
settings = Settings()


# Stampa di diagnostica all'avvio (utile per capire quale backend è attivo).
print(
    f"[CONFIG] Backend LLM: {settings.llm_backend} | "
    f"Modello: {settings.llm_model} | "
    f"Embedding: {settings.embedding_model} ({settings.embedding_device})"
)
