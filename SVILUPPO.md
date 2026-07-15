# GrimoireAI 0.2.5 — Log di Sviluppo

> Cronologia degli step realizzati e di tutte le modifiche al codice.
> Documento complementare a `DOCUMENTAZIONE.md` (che descrive l'architettura):
> qui si racconta il **percorso** e il **perché** delle scelte.

---

## Parte 1 — Costruzione iniziale (5 fasi)

Il progetto 0.2.5 è stato costruito da zero con un approccio a strati, uno per
volta, verificando ogni strato prima di passare al successivo.

### Fase 1 — Dati di gioco in JSON
**Cartella:** `data/systems/dnd5e/`
Idea centrale: le regole D&D 5e vivono in **file JSON**, non nel codice Python.

- `classes.json` — 12 classi: dado vita, caratteristica primaria, tiri salvezza,
  competenze, **tabelle slot** (`full_caster`, `half_caster`, `warlock_pact`),
  trucchetti/incantesimi per livello, **feature per livello**, risorse
  (Rage, Ki, Sneak Attack, Sorcery Points).
- `races.json` — 17 razze con bonus, tratti, lingue.
- `subclasses.json` — sottoclassi per classe + livello di sblocco.
- `alignments.json` — 9 allineamenti con descrizioni.
- Ogni nome tradotto in 5 lingue (en/it/es/fr/de).

### Fase 2 — Motore RAG
**Cartella:** `rag/`
- `config.py` — lettura tipizzata del `.env` (pydantic-settings).
- `llm.py` — client LLM (LM Studio o OpenAI), cache `@lru_cache`.
- `embeddings.py` — modello BGE-M3 multilingua, caricato una volta.
- `vectorstore.py` — **architettura a due livelli**: collection di base `base_srd`
  (condivisa) + collection per sessione; `search()` interroga entrambe.
- `ingestion.py` — parsing PDF → chunk sovrapposti → indicizzazione.
- `chain.py` — catena conversazionale LCEL con memoria e citazione fonti.

### Fase 3 — Schemi Pydantic
**Cartella:** `schemas/`
`character_sheet.py`, `npc.py`, `campaign.py` (poi `monster.py`): definiscono la
struttura esatta che l'AI deve produrre; le `description` dei campi guidano l'AI.

### Fase 4 — Services
**Cartella:** `services/`
- `data/loader.py` — ponte JSON→codice: risoluzione nomi multilingua,
  progressione di classe, quadro incantesimi esatto per livello.
- `structured.py` — motore di generazione validata (JSON → Pydantic).
- `character_sheet.py`, `npc.py`, `campaign.py`, `spell_advisor.py`,
  `translation.py`.

### Fase 5 — Frontend Streamlit
**Cartella:** `frontend/`
- `i18n.py` — traduzioni interfaccia in 5 lingue.
- `common.py` — sidebar condivisa e init sessione.
- `style.py` — tema grafico.
- Pagine: `Home`, `1_Libreria`, `2_Dungeon_Master`, `3_Giocatore`, `4_Chat`.

---

## Parte 2 — Iterazioni e correzioni

Ordine cronologico dei problemi affrontati e delle soluzioni applicate.

### A) Scelta del modello LLM — qwen3.5-9b → qwen2.5-7b
**File:** `.env`
**Problema:** qwen3.5-9b è un modello "reasoning": ragionava sempre (anche con
`/no_think` e `enable_thinking=False`, ignorati via API), consumando tutti i
token nel "pensiero" → `content` vuoto. Inoltre ~9,3 GB + embeddings BGE-M3
saturavano la VRAM da 12 GB → LM Studio scaricava il modello ("Model unloaded").
**Soluzione:** passaggio a **qwen2.5-7b-instruct** (nessun thinking, JSON diretto,
~20-30s a generazione, convive con gli embeddings in GPU).
**Diagnosi:** con `nvidia-smi` (11,7/12 GB usati) e test diretti sull'API LM Studio.

### B) Motore di generazione robusto — `services/structured.py`
Corretti diversi difetti dei modelli locali:
- **Il modello ricopiava lo schema** (restituiva `{"properties": {...}}`). Soluzione:
  `_model_template()` genera un *modello da compilare* con segnaposto descrittivi
  (`{"name": "<stringa: ...>"}`) invece dello schema formale.
- **Blocchi `<think>`** → `_strip_thinking()` li rimuove (anche se troncati).
- **JSON annidato tagliato** → regex fence resa *greedy* (prima `{` … ultima `}`).
- **Wrapper a chiave singola** → `_unwrap_single_key()`.
- **Retry con feedback**: fino a 3 tentativi, ripassando l'errore all'AI; in caso
  di fallimento mostra un estratto della risposta grezza.
- **max_tokens** alzato a 8000 per non troncare le schede lunghe.

### C) Progressione incantesimi corretta
**File:** `data/loader.py`, `services/character_sheet.py`
Le regole nei JSON vengono iniettate nel prompt come vincoli numerici esatti
(es. "Mago L5: 4 trucchetti, slot 4/3/2, almeno 1 di livello 3"; Warlock →
Pact Magic; Ladro → nessun incantesimo).

### D) Unità di misura — `services/units.py`
Selettore Imperiale/Metrico nella sidebar. Doppio meccanismo:
- **istruzione nel prompt** (`unit_instruction`) → l'AI genera già in metri/kg;
- **rete di sicurezza** (`convert_text`, regex) → converte eventuali "feet/pounds"
  rimasti, con la convenzione D&D (5 piedi = 1,5 m → 30 ft = 9 m).
Applicata a schede, NPC e mostri.

### E) Allineamenti
Selettore con descrizione contestuale, passato all'AI per coerenza di
personalità/storia (dati da `alignments.json`).

### F) Persistenza ed evoluzione del PG — `services/storage.py`
- Salvataggio/caricamento di **personaggi** e **campagne** come JSON in
  `data/saves/` (con metadati per l'elenco); salva anche le immagini associate.
- `level_up_character()` — fa **crescere lo stesso PG**: conserva identità (nome,
  caratteristiche, storia) e aggiorna capacità/incantesimi al nuovo livello.

### G) Mostri e campagne bilanciate
**File:** `schemas/monster.py`, `services/monster.py`, `services/campaign.py`
- Generatore di mostri autonomo (lore, tattiche, stat block per un dato CR).
- La campagna genera un **bestiario bilanciato**: `_encounter_guidance(num_players,
  party_level)` calcola i CR adatti (sgherri/standard/boss). Selettori di numero
  giocatori, livello gruppo, numero mostri.

### H) Generazione immagini — `services/image_gen.py`
Ritratti (PG/NPC) e mappe via OpenAI. Modello configurabile (`IMAGE_MODEL`),
default **gpt-image-2** (risposta base64) con fallback per dall-e-3 (URL) e per
la dimensione non supportata. Endpoint esplicito `api.openai.com` per non essere
intercettato da LM Studio.

### I) Export PDF — `services/pdf_export.py`
Scheda personaggio in PDF (fpdf2) con pulizia caratteri e helper `_para()` che
resetta la posizione X (evita l'errore "Not enough horizontal space" di fpdf2).

### J) Tema "Foresta Incantata" — `frontend/style.py`, `.streamlit/config.toml`
Palette verdi bosco + oro antico + smeraldo: sfondo a gradienti (radure di luce),
titoli oro, card a pergamena, bottoni verde→oro con bagliore, sidebar legno scuro,
tab/expander/metriche intonati.

### K) Sezione "Consulta Manuali"
**File:** `services/manual_reader.py`, `frontend/pages/5_Consulta.py`,
`rag/ingestion.py` (mod.), `frontend/i18n.py` (mod.)
Permette di leggere il contenuto dei manuali (SRD + PDF caricati) pagina per
pagina o cercando una parola, senza passare dalla chat. Il testo per pagina viene
salvato durante l'ingestione; per il SRD (già su disco) viene estratto al volo.

---

## Parte 3 — Gestione operativa (lezioni pratiche)

- **Riavvio dopo modifiche:** Streamlit ricarica le pagine ma NON i moduli
  importati (services/rag). Dopo aver cambiato il codice serve un **riavvio
  completo** del processo.
- **Processi zombie:** avvii ripetuti senza chiudere accumulano istanze Streamlit
  (una volta erano 6). Chiuderle tutte prima di rilanciarne una sola.
- **LM Studio:** deve essere acceso con il modello caricato e il server su
  `127.0.0.1:1234` (attenzione: `localhost` e `127.0.0.1` possono differire su
  Windows).
- **VRAM 12 GB (RTX 5070):** il modello LLM + embeddings BGE-M3 in GPU devono
  starci insieme → scelta di un modello 7B invece di 9B.

---

## Stato attuale

**Completo:** dati JSON D&D 5e · RAG a due livelli con SRD · generazione
scheda/NPC/mostri/campagne · multilingua (5 lingue) · unità di misura ·
persistenza · level-up · immagini · export PDF · tema Foresta Incantata ·
consulta manuali.

**Da rifinire:** precisione dell'abbinamento incantesimo↔livello (pescare gli
incantesimi dal SRD via RAG) · generazione immagini locale (Stable Diffusion) come
alternativa gratuita a OpenAI · altri sistemi di gioco oltre a D&D 5e.
