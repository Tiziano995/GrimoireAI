"""
Script di setup: indicizza il manuale SRD di base nel vectorstore condiviso.

Uso:
    1. Metti il PDF del SRD in  data/manuals/srd/
    2. Esegui:  python setup_srd.py
    3. (Opzionale) Per reindicizzare da zero:  python setup_srd.py --force

Va eseguito UNA volta sola. Il SRD diventa la base di regole sempre
disponibile per tutte le sessioni, anche senza manuali caricati dall'utente.
"""

import sys
import io

# La console Windows usa cp1252 e non codifica alcuni caratteri Unicode.
# Forziamo UTF-8 sullo stdout per evitare crash cosmetici a fine script.
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from rag.ingestion import ingest_srd_folder


def main() -> None:
    force = "--force" in sys.argv
    print("=" * 60)
    print("GrimoireAI - Indicizzazione del manuale SRD di base")
    print("=" * 60)
    total = ingest_srd_folder(force=force)
    if total > 0:
        print(f"\n[OK] Completato: {total} chunk indicizzati.")
    else:
        print("\n(Nessun nuovo chunk gia presente o cartella vuota.)")


if __name__ == "__main__":
    main()
