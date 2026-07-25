# =============================================================================
# DOCKERFILE — GrimoireAI
# =============================================================================
# Immagine con supporto GPU (CUDA 12.8): gli embeddings BAAI/bge-m3 girano
# sulla GPU esattamente come in locale. Richiede una GPU NVIDIA e Docker
# configurato per l'accesso GPU (vedi README, sezione "Esecuzione con Docker").
#
# Ubuntu 24.04 include Python 3.12 di default: installiamo 3.13 (versione
# usata dal progetto) dal PPA deadsnakes.
# =============================================================================
FROM nvidia/cuda:12.8.0-runtime-ubuntu24.04

# --- Python 3.13 + strumenti di build (alcune dipendenze compilano wheel nativi) ---
RUN apt-get update && apt-get install -y --no-install-recommends \
        software-properties-common \
    && add-apt-repository -y ppa:deadsnakes/ppa \
    && apt-get update && apt-get install -y --no-install-recommends \
        python3.13 python3.13-venv python3.13-dev \
        build-essential curl \
    && curl -sS https://bootstrap.pypa.io/get-pip.py | python3.13 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Torch con build CUDA PRIMA di requirements.txt: se lo installasse pip come
# dipendenza transitiva di sentence-transformers prenderebbe la build CPU.
RUN python3.13 -m pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cu128

# Le dipendenze cambiano meno spesso del codice: le installiamo in un layer
# separato così Docker le mette in cache e non le reinstalla ad ogni build.
COPY requirements.txt .
RUN python3.13 -m pip install --no-cache-dir -r requirements.txt

COPY . .

# Cartelle attese a runtime (indice vettoriale, manuali caricati, salvataggi):
# in docker-compose.yml sono montate come volumi, qui garantiamo che esistano
# anche per un `docker run` senza compose.
RUN mkdir -p data/vectorstores data/manuals/uploaded data/saves/characters data/saves/campaigns

EXPOSE 8501

CMD ["python3.13", "-m", "streamlit", "run", "frontend/Home.py", \
     "--server.address=0.0.0.0", "--server.port=8501"]
