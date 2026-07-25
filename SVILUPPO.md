# GrimoireAI — Log di Sviluppo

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

### L) Generazione immagini più robusta — fallback e diagnostica
**File:** `services/image_gen.py`
Aggiunto un fallback automatico: se il modello OpenAI configurato
(`gpt-image-2`) fallisce, il sistema stampa l'errore completo in console e
riprova con `gpt-image-1` prima di arrendersi. Durante il test è emerso un bug
introdotto nella stessa modifica: il carattere `→` nella stringa di log non è
codificabile dalla console Windows (cp1252), quindi l'`except` andava in crash
**prima** che il retry potesse scattare — mascherando l'errore vero (un
`APIConnectionError` transitorio). Corretto sostituendo `→`/`1°` con `->`/`1o`.
Verificato con un test reale: `gpt-image-2` genera un ritratto valido (PNG,
~2,4 MB) dopo il fallito primo tentativo di connessione.

### M) Ottimizzazione: cache, deduplicazione, bug fix (refactoring ampio)
**File:** `rag/vectorstore.py`, `rag/llm.py`, `services/_common.py` (nuovo),
`services/units.py`, `frontend/common.py`, tutte le pagine, `data/loader.py`,
`frontend/i18n.py`, `frontend/style.py`
Prima di procedere: `git init` + commit di backup (il progetto non aveva
controllo versione).
- **Performance (impatto maggiore)** — `get_base_vectorstore()`/
  `get_session_vectorstore()` in `rag/vectorstore.py` ricreavano un oggetto
  Chroma a ogni chiamata: fino a 8-10 istanze per una singola generazione di
  scheda, 2 per ogni rerun della sidebar. Aggiunto `@lru_cache` (pattern già
  usato in `llm.py`/`embeddings.py`) con invalidazione esplicita in
  `reset_session()` e nel re-index forzato del SRD. Cache anche su
  `manual_reader.get_pdf_bytes()` (il download PDF rileggeva l'intero file a
  ogni rerun).
- **Deduplicazione backend** — nuovo `services/_common.py`: `gather_context()`
  (raccolta RAG con dedup, prima copiata in 3 file), `unit_block()`,
  `normalize_subclass()`, `language_rule()`. `services/units.py` guadagna
  `convert_stat_block()` (ricorsivo). `rag/llm.py` guadagna `llm_text()`
  (estrazione testo dalla risposta LLM, prima triplicata).
- **Bug fix** — `services/campaign.py` non applicava mai la conversione
  metrica (`convert_text`), a differenza di NPC e mostri: con
  `unit_system="metric"` il bestiario di una campagna restava in piedi/libbre.
  Corretto allineando `campaign.py` agli altri generatori.
- **Deduplicazione frontend** — `frontend/common.py` guadagna `setup_page()`
  (preambolo config+tema+sessione+sidebar, prima ripetuto in 6 pagine),
  `run_service()` (spinner+try/except, prima ripetuto ~11 volte),
  `parchment_card()`, `render_sources()`, `render_stat_block()` (spostato da
  `2_Dungeon_Master.py`, dove viveva fuori posto), `choice_with_custom()`
  (selettore con opzione personalizzata, prima ripetuto 5 volte). Tutte e 6 le
  pagine aggiornate per usarli.
- **Codice morto rimosso** — `services/units.py` (`meters_to_feet`,
  `kg_to_pounds`, mai chiamate), `data/loader.py` (`get_class_ids` e l'intera
  catena di risoluzione razze `_build_race_name_index`/`resolve_race_id`/
  `get_race`, mai usata — l'equivalente per le classi resta perché è vivo),
  due chiavi i18n (`generate`, `portrait`), CSS `.manual-page` (residuo di un
  vecchio lettore testuale sostituito dal rendering a immagini in Consulta).
  `services/translation.py` **conservato** deliberatamente (feature futura),
  nonostante non sia ancora importato da nessuna pagina.
- Verificato con: unit test sugli helper, test di identità/invalidazione della
  cache Chroma, ricerca RAG reale sul SRD, smoke test delle 6 pagine
  (`streamlit.testing.v1.AppTest`), generazione NPC reale via LM Studio in
  metrico, conversione di una `Campaign` sintetica su tutti i campi.

### N) Backend immagini via Hugging Face Inference API
**File:** `rag/config.py`, `services/image_gen.py`, `.env`/`.env.example`,
`requirements.txt`, `frontend/i18n.py`
Aggiunto un secondo backend per la generazione immagini, **Hugging Face
Inference API** (modello `black-forest-labs/FLUX.1-schnell`), diventato il
default (`IMAGE_BACKEND=hf_api`) perché gratuito entro i rate limit — OpenAI
resta selezionabile con `IMAGE_BACKEND=openai`. `_generate()` diventa un
dispatcher sul backend configurato; `"local"` è riservato come punto di
aggancio per una futura generazione con diffusers. Il contratto pubblico
(byte PNG in uscita) resta invariato, quindi nessuna modifica a pagine o
storage. Gestione dedicata degli errori dell'Inference API: 429 (rate limit)
e 503 (modello in caricamento sui server HF) restituiscono messaggi
comprensibili invece del traceback grezzo. `is_available()` diventa
backend-aware (controlla `HF_TOKEN` o `OPENAI_API_KEY` a seconda del backend
attivo).

### O) Ambiente Python: due progetti diversi e CUDA mancante
**File:** nuovo `.venv` dedicato dentro `GRIMOIREAI 0.2.5/`
Diagnosticati due problemi distinti dietro lo stesso sintomo ("non genera
immagini/non carica l'SRD/torchvision mancante"):
1. Sul PC esiste un secondo progetto, **`C:\python\GRIMOIREAI`** (senza
   suffisso di versione), con il proprio `.venv` più vecchio: usa solo il
   backend OpenAI (mai aggiornato con il lavoro di questa sessione) e ha
   un'installazione di `transformers`/`diffusers` incompleta (manca
   `torchvision`). Eseguire l'app da lì spiegava sia "genera sempre con
   OpenAI" sia il crash su `torchvision`.
2. Il progetto (`GRIMOIREAI 0.2.5`) non aveva mai avuto un `.venv` proprio:
   a seconda del terminale, Streamlit poteva partire con l'interprete Python
   di sistema, la cui build di torch è **CPU-only**. Con
   `EMBEDDING_DEVICE=cuda` nel `.env`, il caricamento degli embeddings
   falliva con `Torch not compiled with CUDA enabled` — errore inghiottito
   silenziosamente dal `try/except` della sidebar (`has_any_manual()`), che
   quindi mostrava solo "SRD non disponibile" invece dell'errore reale.
**Soluzione:** creato un `.venv` dedicato dentro `GRIMOIREAI 0.2.5/`, con
torch installato dalla build CUDA (`--index-url .../whl/cu128`) **prima** di
`requirements.txt` (altrimenti pip installerebbe la build CPU come
dipendenza transitiva di sentence-transformers). Verificato:
`torch.cuda.is_available() == True`, GPU RTX 5070 rilevata, SRD di nuovo
visibile (2738 chunk), ricerca RAG funzionante. Vecchio processo Streamlit
(interprete sbagliato) fermato e riavviato con il venv corretto.

### P) Secondo modello LLM supportato: Gemma 4 (google/gemma-4-e4b)
**File:** `.env`, `.env.example`, memoria di progetto
Testato `google/gemma-4-e4b` (Google, rilasciato aprile 2026) come alternativa
a qwen2.5-7b per il backend LLM. Preoccupazione iniziale: come qwen3.5-9b,
Gemma 4 ha reasoning integrato e non disattivabile (confermato bug noto su
LM Studio) — rischio di ripetere il problema "risposta vuota" già visto in
passato. Verificato che **non è un problema**: LM Studio espone il reasoning
di Gemma nel campo separato `reasoning_content`, non mescolato dentro
`content` con tag `<think>` come fa Qwen3 — quindi `services/structured.py`
non ha bisogno di alcuna modifica. Test end-to-end (`generate_npc`): il primo
tentativo ha fallito la validazione Pydantic (stat_block reso come stringa),
ma il retry automatico esistente ha recuperato producendo un NPC valido in
45,9s (contro i 20-30s tipici di qwen2.5-7b).

**Risultato: due modelli LLM locali supportati**, selezionabili con
`LLM_MODEL` nel `.env` senza alcuna modifica di codice (l'architettura di
`rag/llm.py`/`services/structured.py` è già generica su qualsiasi modello
esposto da LM Studio):
- **qwen2.5-7b-instruct-1m** — default consigliato: niente reasoning, JSON
  diretto, ~20-30s a generazione, mai fallita la validazione al primo
  tentativo nei test.
- **google/gemma-4-e4b** — alternativa con reasoning integrato: ~45s a
  generazione, qualità narrativa non ancora misurata a parità di prompt
  rispetto a qwen2.5-7b (nessun confronto qualitativo diretto finora, solo
  velocità/affidabilità).

---

## Parte 3 — Containerizzazione e distribuzione

### Q) Dockerfile, docker-compose e README standardizzato
**File:** `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `README.md`
Aggiunto il supporto Docker con GPU: immagine basata su
`nvidia/cuda:12.8.0-runtime-ubuntu24.04` (Ubuntu 24.04 include Python 3.12 di
default, Python 3.13 installato dal PPA deadsnakes), torch installato dalla
build CUDA prima di `requirements.txt` (stesso ordine usato per il `.venv`
locale). `docker-compose.yml` gestisce un solo servizio (Streamlit, non c'è
un backend FastAPI separato in questo progetto): espone la porta 8501, monta
come volumi i dati generati a runtime (`data/vectorstores`, `data/saves`,
`data/manuals/uploaded`), riserva l'accesso GPU (`deploy.resources.
reservations.devices`) e sovrascrive `LM_STUDIO_BASE_URL` verso
`host.docker.internal` — LM Studio è un'app desktop e resta sull'host, non
va dockerizzata. Build verificata con `docker compose build` (immagine reale,
non solo validazione sintattica).

Il `README.md` è stato scritto standardizzando lo stile su quello dei
progetti in `PROGETTI\MODULO 6\` (separatori ASCII, struttura ad albero,
sezioni "Fase/Livello N", guida all'esecuzione, tabelle finali) — adattato
per non attribuire falsamente GrimoireAI al corso Epicode (di cui non fa
parte): firma finale "Sviluppato da: Tiziano Russo" senza menzione del corso.

---

## Parte 4 — Nuove funzionalità

### R) Mappe da combattimento tattiche con griglia
**File:** `services/image_gen.py`, `frontend/pages/2_Dungeon_Master.py`,
`frontend/i18n.py`
Le mappe generate erano solo scene panoramiche di ambientazione
(`generate_map()`), non arene tattiche giocabili. Confrontando con una
raccolta di riferimento (`data/MAPPE_ESEMPIO/`, mappe DnDavid) emergono i
tratti distintivi di una vera battle map: inquadratura ravvicinata e
ortogonale (non un paesaggio), un'area di combattimento chiusa e delimitata
(stanza/arena/cortile), elementi di terreno tattico (piattaforme, coperture,
trappole, dislivelli) e soprattutto una **griglia quadrata** per il movimento.

Decisione tecnica chiave: la griglia **non** va chiesta all'AI nel prompt. I
modelli di diffusione (FLUX, gpt-image) disegnano male i pattern geometrici
regolari — linee storte, spaziatura irregolare — un limite noto e non
aggirabile con il prompt engineering. Soluzione: il prompt di
`generate_battle_map()` chiede solo l'illustrazione (arena delimitata +
elementi tattici, esplicitamente "no grid, no text"), e `_overlay_grid()`
disegna la griglia in **post-produzione con Pillow**, sempre perfettamente
regolare qualunque sia il backend/modello usato. Le celle sono quadrate
(coerente con la convenzione D&D: una cella = 5 piedi), il numero di colonne
è configurabile (default 20).

Primo test: griglia quasi invisibile nelle zone in ombra (linee nere,
alpha 90/255 su sfondo scuro tipico dei dungeon). Corretto alzando l'opacità
a 160/255 e lo spessore a 2px: leggibile su qualunque sfondo, verificato
visivamente sul risultato generato.

Frontend: nel tab Mappa di `2_Dungeon_Master.py`, un radio "Ambientazione /
Combattimento" sceglie quale delle due funzioni chiamare (`generate_map()` o
`generate_battle_map()`); `generate_map()` resta invariata.

**Correzione successiva — fedeltà alla descrizione.** Segnalato che le
battle map non seguivano bene la descrizione richiesta. Diagnosi con un test
A/B (stessa descrizione, "before" vs "after"): il prompt originale elencava
sempre una lista fissa di elementi generici ("raised platforms, obstacles,
cover, elevation changes...") che competeva con la descrizione dell'utente
invece di lasciarla guidare la scena, e le negazioni ("no grid, no text...")
erano scritte nel prompt *positivo* invece che nel parametro `negative_prompt`
dedicato dell'API (che esiste ma non veniva usato). Corretto: la descrizione
va in testa al prompt senza elementi generici concorrenti, le negazioni sono
passate come `negative_prompt` separato (propagato in `_generate()` e
`_generate_hf()`; ignorato senza errori dal backend OpenAI, che non ha un
parametro equivalente). Verificato con la stessa descrizione (ponte di nave
pirata con cannoni, sartiame, botti) prima/dopo: gli elementi richiesti sono
ora chiaramente riconoscibili invece che generici. Nota: FLUX.1-schnell (HF,
il backend testato inizialmente) è un modello "veloce/distillato" con fedeltà
al prompt strutturalmente inferiore a gpt-image; il fix del prompt aiuta
entrambi i backend ma il divario di fedeltà tra i due resta un limite del
modello, non del prompt.

Durante la verifica, scoperto un problema indipendente: l'account Hugging
Face aveva esaurito i crediti mensili gratuiti dell'Inference API (HTTP 402,
"You have depleted your monthly included credits"), non gestito esplicitamente
nel codice (solo 429/503/401/403 lo erano). Aggiunto un messaggio dedicato in
`_generate_hf()`.

---

## Parte 5 — Gestione operativa (lezioni pratiche)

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
- **Ambiente Python non isolato:** senza un `.venv` dedicato al progetto,
  l'interprete usato dipende dal terminale (PATH) — rischio concreto di far
  girare l'app con torch CPU-only o con le dipendenze di un progetto diverso.
  Un `.venv` dentro la cartella del progetto elimina l'ambiguità una volta
  per tutte.
- **Errori inghiottiti dai `try/except` della UI:** `has_any_manual()` nella
  sidebar cattura qualunque eccezione per non far crashare la UI, ma questo
  può nascondere errori reali (es. CUDA non disponibile) dietro un generico
  "manuali non disponibili" — utile ricordarlo in diagnosi, il messaggio
  visibile in UI non è sempre l'errore di fondo.

---

## Stato attuale

**Completo:** dati JSON D&D 5e · RAG a due livelli con SRD (vectorstore
cachato) · generazione scheda/NPC/mostri/campagne (conversione metrica
coerente ovunque) · multilingua (5 lingue) · unità di misura · persistenza ·
level-up · immagini (Hugging Face gratuito di default, OpenAI in alternativa,
fallback e diagnostica errori) · **mappe da combattimento tattiche con
griglia** oltre a quelle di ambientazione · export PDF · tema Foresta
Incantata · consulta manuali · `.venv` dedicato con CUDA · containerizzazione
Docker con GPU · README standardizzato · due modelli LLM locali supportati.

**Da rifinire:** precisione dell'abbinamento incantesimo↔livello (pescare gli
incantesimi dal SRD via RAG) · generazione immagini **locale** (diffusers,
backend `"local"` già predisposto come stub) · confronto qualitativo tra
modelli LLM locali (qwen2.5-7b vs modelli reasoning come gemma-4-e4b) · altri
sistemi di gioco oltre a D&D 5e.
