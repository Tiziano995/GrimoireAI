# GrimoireAI — Documentazione del Progetto

> Assistente AI per giochi di ruolo da tavolo, con RAG sui manuali, generazione
> di contenuti (personaggi, NPC, mostri, campagne), immagini, persistenza e
> interfaccia multilingua. Gira in locale con LM Studio.

---

## 1. Cos'è e a cosa serve

GrimoireAI è un'applicazione web pensata per giocatori e Dungeon Master di GdR
da tavolo (D&D 5e). L'utente carica i propri manuali in PDF e l'intelligenza
artificiale li usa come fonte per generare contenuti di gioco **accurati e
coerenti con le regole**, invece di inventarli.

Il principio guida è la **separazione tra struttura e contenuto**:

- I **dati di gioco** (classi, razze, sottoclassi, allineamenti, progressioni)
  vivono in file **JSON** consultati dal programma → garantiscono la correttezza
  meccanica (quanti incantesimi, di che livello, quali capacità per livello).
- Il **contenuto descrittivo** (testi degli incantesimi, lore, regole) viene
  recuperato dai **manuali PDF** tramite RAG → garantisce l'aderenza ai libri.
- L'**AI** fa da collante: combina struttura e contenuto in un output validato.

Tutto gira **in locale** tramite LM Studio (nessun dato inviato online); solo la
generazione di immagini, opzionale, usa un servizio esterno.

---

## 2. Architettura a strati

Il progetto è organizzato in 5 strati indipendenti. Ogni strato ha una
responsabilità precisa e non conosce i dettagli degli altri.

```
┌─────────────────────────────────────────────────────────────┐
│  FRONTEND (Streamlit)   Home · Libreria · Giocatore · DM · Chat │
├─────────────────────────────────────────────────────────────┤
│  SERVICES               logica di generazione e persistenza    │
├─────────────────────────────────────────────────────────────┤
│  SCHEMAS (Pydantic)     contratti dell'output dell'AI          │
├─────────────────────────────────────────────────────────────┤
│  RAG                    LLM · embeddings · vectorstore · catena │
├─────────────────────────────────────────────────────────────┤
│  DATA (JSON + loader)   regole di gioco D&D 5e                 │
└─────────────────────────────────────────────────────────────┘
```

Statistiche: **38 file**, **~3.600 righe** di Python, 4 file JSON di dati.

---

## 3. Stack tecnologico

| Componente | Tecnologia | Ruolo |
|---|---|---|
| Interfaccia | **Streamlit** | Web app multipagina |
| LLM locale | **LM Studio** — due modelli supportati: **qwen2.5-7b-instruct** (default, veloce) o **google/gemma-4-e4b** (reasoning, più lento) | Generazione testo/JSON |
| Orchestrazione AI | **LangChain (LCEL)** | Catene e prompt |
| Embeddings | **BAAI/bge-m3** (HuggingFace) | Ricerca semantica multilingua |
| Vector DB | **ChromaDB** | Indice dei manuali |
| Validazione | **Pydantic v2** | Struttura degli output AI |
| PDF | **fpdf2** | Esportazione schede |
| Immagini | **Hugging Face Inference API** (FLUX.1-schnell, default) / **OpenAI** (gpt-image) | Ritratti e mappe (opzionale, backend selezionabile) |
| Config | **pydantic-settings** | Lettura del `.env` |
| Container | **Docker** (immagine CUDA) | Deploy riproducibile con GPU |

---

## 4. STRATO DATI — `data/`

### `data/systems/dnd5e/*.json`
Le regole di D&D 5e codificate come dati, non come codice:

- **`classes.json`** — le 12 classi con: dado vita, caratteristica primaria,
  tiri salvezza, competenze, **tabelle slot incantesimo** (full/half/pact),
  trucchetti e incantesimi conosciuti per livello, **feature livello per
  livello**, risorse (Rage, Ki, Sneak Attack…). Include 3 tabelle slot
  riutilizzabili: `full_caster`, `half_caster`, `warlock_pact`.
- **`races.json`** — 17 razze con bonus alle caratteristiche, tratti, lingue.
- **`subclasses.json`** — tutte le sottoclassi per classe + livello di sblocco.
- **`alignments.json`** — i 9 allineamenti con descrizioni complete.

Ogni nome è tradotto in 5 lingue (`{"en": "Wizard", "it": "Mago", ...}`).

### `data/loader.py` (304 righe)
Il **ponte** tra i JSON e il resto del programma. Carica i file una sola volta
(`@lru_cache`) ed espone funzioni pulite:

- `resolve_class_id("Mago")` → `"wizard"` (risoluzione nomi multilingua tramite
  un indice costruito da tutte le traduzioni).
- `get_class_features(class, level)` → lista cumulativa delle capacità dal
  livello 1 al livello dato.
- `get_spellcasting_summary(class, level)` → il **dato preciso** da iniettare nel
  prompt: tipo di incantatore, trucchetti, incantesimi conosciuti/preparati,
  slot per livello, livello massimo, gestione speciale del Warlock (Pact Magic).

Esempio: per "Mago livello 5" restituisce `slots=[4,3,2], cantrips=4, max_level=3`
— esattamente i valori del manuale.

---

## 5. STRATO RAG — `rag/`

RAG = *Retrieval-Augmented Generation*: prima **cerca** nei manuali, poi
**inietta** i risultati nel prompt.

### `rag/config.py`
Legge il `.env` in modo tipizzato (pydantic-settings) ed espone l'oggetto
`settings` con backend LLM, modello, device embeddings, percorsi, parametri di
chunking. Calcola anche i percorsi assoluti (vectorstore, SRD, dati).

### `rag/llm.py`
Crea il client LLM (`ChatOpenAI`). Punta a LM Studio (`127.0.0.1:1234`) con
`api_key="lm-studio"` segnaposto, oppure a OpenAI. Cache con `@lru_cache`.

### `rag/embeddings.py`
Carica **BGE-M3** (modello multilingua) una sola volta. Multilingua significa
che una domanda in italiano trova paragrafi in un manuale inglese.

### `rag/vectorstore.py` (136 righe) — *architettura a due livelli*
La scelta di design centrale:

- **collection di base `base_srd`** — il manuale SRD open-source, indicizzato una
  volta, condiviso da tutte le sessioni (il "pavimento" sempre disponibile).
- **collection per sessione `session_<id>`** — i manuali caricati dall'utente.

La funzione `search()` interroga **prima** i manuali dell'utente, **poi** il SRD,
unendo i risultati senza duplicati. Così il programma non è mai "vuoto" e i
manuali personali hanno priorità.

I factory `get_base_vectorstore()`/`get_session_vectorstore()` sono cachati con
`@lru_cache` (stesso pattern di `llm.py`/`embeddings.py`): prima venivano
ricreati a ogni ricerca (fino a 8-10 volte per una singola generazione di
scheda), ora una sola istanza per collection. Chi cancella una collection
(`reset_session`, re-index forzato del SRD) invalida la cache con
`.cache_clear()`.

### `rag/ingestion.py`
Elabora i PDF: parsing (pypdf) → suddivisione in chunk sovrapposti
(`RecursiveCharacterTextSplitter`, 800 caratteri, overlap 150) → calcolo
embeddings → salvataggio in Chroma. Due ingressi: `ingest_pdf_bytes()` (utente)
e `ingest_srd_folder()` (SRD di base, lanciato da `setup_srd.py`).

### `rag/chain.py` (138 righe)
La catena conversazionale per la chat, in **LCEL puro**:
1. riformula la domanda usando la cronologia ("E lui?" → "Chi è il villain?");
2. cerca nei manuali;
3. genera la risposta basandosi **solo** sul contesto trovato;
4. mantiene la memoria per sessione e cita le fonti.

---

## 6. STRATO SCHEMAS — `schemas/`

Definiscono la **struttura esatta** che l'AI deve produrre. Pydantic valida che
l'output sia completo e ben tipizzato; se manca un campo, il service riprova.

- **`character_sheet.py`** — `CharacterSheet` con `Abilities` (6 caratteristiche),
  liste di `Feature` (capacità/tratti), `Spell` (con tutti i campi meccanici:
  livello, scuola, gittata, durata, componenti, descrizione), competenze,
  equipaggiamento, allineamento, sottoclasse, storia.
- **`npc.py`** — `NPC`: parte narrativa + `stat_block` (dict flessibile).
- **`monster.py`** — `Monster`: lore, tattiche, CR, `stat_block`.
- **`campaign.py`** — `Campaign`: cornice narrativa + `Session` + **`monsters`**
  (bestiario bilanciato).

Le `description` dei campi fanno anche da istruzione all'AS su cosa scrivere e in
che lingua.

---

## 7. STRATO SERVICES — `services/`

### `services/structured.py` (215 righe) — *il motore di generazione*
Il pezzo tecnicamente più interessante. Trasforma un'istruzione + uno schema
Pydantic in un oggetto validato, gestendo i difetti dei modelli locali:

- **`_model_template()`** — invece di mostrare all'AI lo schema JSON formale (che
  i modelli piccoli tendono a **ricopiare**), genera un *modello da compilare*
  con segnaposto descrittivi:
  ```json
  { "name": "<stringa: Nome proprio dell'NPC>", "race": "<stringa: ...>" }
  ```
  È ricorsivo: gestisce modelli annidati, liste, `Optional`, dizionari.
- **`_strip_thinking()`** — rimuove i blocchi `<think>...</think>` dei modelli
  "reasoning", anche se troncati.
- **`_extract_json()`** — estrae il JSON ripulendo fence markdown e testo extra
  (regex *greedy* dalla prima `{` all'ultima `}`).
- **`_unwrap_single_key()`** — se l'AI avvolge l'output in `{"CharacterSheet": {…}}`,
  lo scarta.
- **retry con feedback**: se la validazione fallisce, ripropone l'errore all'AI
  fino a 3 volte; in caso di errore finale mostra un estratto della risposta
  grezza per la diagnosi.

### `services/character_sheet.py` (252 righe)
Il cuore funzionale. Unisce i tre pilastri:
1. **loader** → istruzioni precise su feature e incantesimi (numeri esatti);
2. **RAG** → descrizioni dai manuali;
3. **structured** → generazione validata.

Costruisce istruzioni come *"Mago livello 5: genera 4 trucchetti e incantesimi
preparati di livello 1-3, slot 4×liv1, 3×liv2, 2×liv3, almeno 1 di livello 3"*.
Contiene anche `level_up_character()`: fa **evolvere** un PG mantenendo identità
(nome, caratteristiche, storia) e aggiornando capacità/incantesimi al nuovo
livello.

### Altri service di generazione
- **`npc.py`** — NPC narrativi + meccanici, con progressione di classe se nota.
- **`monster.py`** — mostri con lore, tattiche e stat block per un dato CR.
- **`campaign.py`** — campagne con **bestiario bilanciato**: la funzione
  `_encounter_guidance(num_players, party_level)` calcola i CR adatti (sgherri /
  standard / boss) in base a numero e livello dei giocatori.
- **`spell_advisor.py`** — consulente di incantesimi via RAG.
- **`translation.py`** — traduzione che preserva i termini tecnici.

### Service di supporto
- **`units.py`** — sistema imperiale/metrico. Doppio meccanismo: istruzione nel
  prompt (genera già in metri/kg) + **rete di sicurezza** `convert_text()`/
  `convert_stat_block()` (ricorsiva, per i blocchi statistiche annidati) che
  converte con regex eventuali "feet/pounds" rimasti (usa la convenzione D&D:
  5 piedi = 1,5 m → 30 ft = 9 m). Applicata a schede, NPC, mostri **e campagne**
  (bestiario incluso).
- **`storage.py`** (160 righe) — **persistenza**: salva/carica personaggi e
  campagne come JSON in `data/saves/`, con metadati per l'elenco. Permette di
  riprendere campagne e far crescere lo stesso PG (salvataggio sovrascritto sullo
  stesso id durante il level-up). Salva anche le immagini associate (ritratto,
  mappa).
- **`image_gen.py`** — ritratti (PG/NPC) e mappe, backend selezionabile via
  `IMAGE_BACKEND` nel `.env`: **`hf_api`** (default, Hugging Face Inference API,
  modello FLUX.1-schnell, gratuito entro i rate limit mensili) oppure
  **`openai`** (gpt-image-2 con fallback automatico a gpt-image-1). Gestisce
  gli errori dell'Inference API con messaggi dedicati (429 → troppe richieste,
  503 → modello in caricamento, 402 → crediti mensili gratuiti esauriti).
  `"local"` è riservato come punto di aggancio futuro per la generazione con
  diffusers. Restituisce sempre byte PNG, qualunque sia il backend. Due tipi
  di mappa: **`generate_map()`** (ambientazione, formato panoramico) e
  **`generate_battle_map()`** (mappa tattica da combattimento: inquadratura
  ravvicinata di un'arena delimitata, e un'effettiva **griglia quadrata
  sovrapposta in post-produzione** con Pillow — i modelli di diffusione
  disegnano male le griglie geometriche via prompt, quindi l'AI genera solo
  l'illustrazione e `_overlay_grid()` disegna le linee, sempre regolari). La
  descrizione dell'utente va in testa al prompt senza elementi generici
  concorrenti (riduce la fedeltà su prompt lunghi/compositi) e i vincoli
  negativi ("no grid, no text...") passano dal parametro `negative_prompt`
  dedicato dell'API invece che dal prompt principale.
- **`pdf_export.py`** — esporta la scheda in PDF (fpdf2) con pulizia caratteri
  per compatibilità font.
- **`_common.py`** — helper condivisi dai generatori (scheda/NPC/mostro/
  campagna): `gather_context()` (raccolta RAG con dedup), `unit_block()`,
  `normalize_subclass()`, `language_rule()`. Introdotto per eliminare la
  duplicazione degli stessi blocchi in 4 file distinti.

---

## 8. STRATO FRONTEND — `frontend/`

### Infrastruttura
- **`_bootstrap.py`** — aggiunge la radice al `PYTHONPATH` (Streamlit avvia i
  file da `frontend/`).
- **`i18n.py`** (168 righe) — traduzioni dell'interfaccia in 5 lingue + funzione
  `t(chiave, lingua)` con ripiego su inglese.
- **`common.py`** — sidebar condivisa (lingua, sistema, **unità di misura**,
  stato manuali) e inizializzazione della sessione. Espone anche gli helper
  usati da tutte le pagine: `setup_page()` (preambolo config+tema+sessione+
  sidebar), `run_service()` (spinner + gestione errori uniforme attorno alle
  chiamate ai servizi), `parchment_card()` (context manager per il riquadro a
  tema), `render_sources()`, `render_stat_block()`, `choice_with_custom()`
  (selettore con opzione "personalizzato"/"nessuna").
- **`style.py`** — tema grafico "pergamena".

### Pagine
- **`Home.py`** — avvio, scelta lingua/sistema, navigazione.
- **`1_Libreria.py`** — caricamento dei manuali PDF.
- **`3_Giocatore.py`** (307 righe) — scheda personaggio (selettori → generazione
  → visualizzazione con incantesimi raggruppati per livello), consulente
  incantesimi, **ritratto**, **salva/carica**, **level-up**, export PDF.
- **`2_Dungeon_Master.py`** (323 righe) — 4 tab: **Campagna** (con selettori
  giocatori/livello/mostri + bestiario + salva/carica), **NPC** (+ ritratto),
  **Mostri**, **Mappa**.
- **`4_Chat.py`** — chat libera con cronologia e citazione delle fonti.

Quando si cambia lingua nella sidebar, **tutto** si adatta: etichette (i18n),
selettori (dati JSON tradotti) e contenuti generati (lingua passata all'AI).

---

## 9. Problemi tecnici risolti (i punti "interessanti")

Questi sono i passaggi che mostrano il lavoro di ingegneria dietro il progetto:

1. **Progressione incantesimi sbagliata** → risolto spostando le regole nei JSON
   e iniettando i numeri esatti nel prompt (Mago L5 ha gli incantesimi giusti,
   il Warlock usa il Pact Magic, il Ladro non ha magie).

2. **Scelta del modello LLM** → qwen3.5-9b (reasoning) produceva risposte vuote
   (consumava i token a "ragionare") e saturava la VRAM da 12 GB. Passaggio a
   **qwen2.5-7b-instruct**: niente thinking, JSON diretto, ~20-30s a generazione.
   Testato anche **google/gemma-4-e4b** come seconda opzione: a differenza di
   qwen3.5-9b il suo reasoning non rompe la pipeline (LM Studio lo espone in un
   campo separato, `reasoning_content`, mai mescolato nel `content` che viene
   parsato), quindi **entrambi i modelli sono supportati e selezionabili** via
   `LLM_MODEL` nel `.env`: qwen2.5-7b resta il default consigliato (più
   veloce, ~20-30s), gemma-4-e4b è l'alternativa per chi preferisce un modello
   più recente/con reasoning a costo di maggiore latenza (~45s).

3. **Il modello ricopiava lo schema** → risolto con il *template da compilare*
   (segnaposto invece dello schema formale).

4. **Output non-JSON / reasoning** → parser robusto: strip `<think>`, estrazione
   greedy, unwrap, retry con feedback.

5. **Gestione VRAM (12 GB)** → diagnosi con `nvidia-smi`, scelta di un modello che
   convive con gli embeddings BGE-M3 in GPU.

6. **Unità di misura** → doppio meccanismo (prompt + rete di sicurezza regex) con
   la convenzione D&D per numeri tondi.

7. **Persistenza ed evoluzione del PG** → salvataggio su JSON e level-up che
   conserva l'identità del personaggio.

8. **Vectorstore ricreato a ogni ricerca** → i factory Chroma non erano cachati:
   fino a 8-10 istanze per una singola generazione, 2 a ogni rerun della sidebar.
   Risolto con `@lru_cache` (stesso pattern di `llm.py`/`embeddings.py`) e
   invalidazione esplicita nei punti che cancellano una collection.

9. **Bug di consistenza: campagne senza conversione metrica** → a differenza di
   NPC e mostri, `generate_campaign()` non applicava mai `convert_text()`: con
   `unit_system="metric"` il bestiario di una campagna poteva restare in
   piedi/libbre. Risolto allineando `campaign.py` agli altri generatori.

10. **Ambiente Python duplicato/sbagliato** → il progetto non aveva un `.venv`
    dedicato: a seconda del terminale l'app poteva avviarsi con l'interprete di
    sistema (torch CPU-only → `Torch not compiled with CUDA enabled`, SRD non
    caricato perché `has_any_manual()` inghiotte l'eccezione) o addirittura con
    il venv di un progetto precedente/diverso (`C:\python\GRIMOIREAI`, senza
    suffisso di versione, con solo il backend OpenAI e dipendenze rotte).
    Risolto creando un `.venv` dedicato dentro la cartella del progetto, con
    torch installato dalla build CUDA (`--index-url .../whl/cu128`).

11. **Generazione immagini: errore di rete mascherato** → un bug nella stampa di
    diagnostica del fallback (carattere `→` non codificabile dalla console
    Windows/cp1252) faceva crashare l'`except` prima che il retry automatico
    potesse scattare, nascondendo l'errore reale (un `APIConnectionError`
    transitorio). Risolto sostituendo il carattere e verificando che il retry
    funzioni davvero.

12. **Mappe da combattimento: la griglia non si può chiedere all'AI** → le
    mappe generate erano scene panoramiche di ambientazione, non arene
    tattiche giocabili. Tentare di ottenere una griglia quadrata via prompt
    è inaffidabile: i modelli di diffusione (FLUX, gpt-image) disegnano
    pattern geometrici regolari con linee storte e spaziatura irregolare.
    Risolto separando le responsabilità: il prompt chiede solo l'illustrazione
    (arena delimitata + elementi tattici, esplicitamente "no grid"), poi
    `_overlay_grid()` disegna la griglia in post-produzione con Pillow — linee
    sempre perfettamente regolari, indipendentemente dal modello di immagini.
    Anche l'opacità delle linee ha richiesto un secondo passaggio: il primo
    tentativo (alpha 90/255) spariva nelle zone in ombra tipiche dei dungeon;
    alzata a 160/255 con spessore 2px resta leggibile su qualunque sfondo.

13. **Mappe da combattimento: fedeltà alla descrizione** → un prompt lungo con
    una lista fissa di elementi generici ("raised platforms, obstacles,
    cover...") competeva con la descrizione dell'utente invece di lasciarla
    guidare la scena; le negazioni erano nel prompt positivo invece che nel
    parametro `negative_prompt` dedicato dell'API. Risolto accorciando il
    prompt (descrizione in testa, senza elementi concorrenti) e spostando le
    negazioni nel parametro giusto. Verificato con un test A/B a parità di
    descrizione: elementi richiesti chiaramente riconoscibili invece che
    generici. Nota: FLUX.1-schnell (backend Hugging Face) resta
    strutturalmente meno fedele al prompt di gpt-image (è un modello
    "veloce/distillato" per design) — il fix aiuta entrambi i backend ma non
    elimina questo divario tra modelli.

---

## 10. Come si avvia

### In locale
```powershell
# 0. (Una volta) crea il venv dedicato e installa le dipendenze:
python -m venv .venv
.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
# 1. Avvia LM Studio con uno dei due modelli supportati (server su 127.0.0.1:1234):
#    qwen2.5-7b-instruct-1m (default, veloce) oppure google/gemma-4-e4b
#    (reasoning, più lento) — si sceglie con LLM_MODEL nel .env
# 2. (Una volta) indicizza il SRD:
python setup_srd.py
# 3. Avvia l'app:
python -m streamlit run frontend/Home.py
# 4. Apri http://localhost:8501
```

### Con Docker
```bash
cp .env.example .env      # compila i valori (modello LLM, token HF...)
docker compose up --build
```
Immagine con supporto GPU (CUDA 12.8): richiede Docker Desktop con backend
WSL2 e supporto GPU attivo. LM Studio resta un'app sull'host (non va
dockerizzata): il container lo raggiunge tramite `host.docker.internal`,
sovrascritto automaticamente nel `docker-compose.yml`. Vedi `README.md` per i
dettagli (volumi persistenti, fallback senza GPU).

---

## 11. Stato e sviluppi futuri

**Fatto:** dati JSON D&D 5e · RAG a due livelli con SRD (vectorstore cachato) ·
generazione scheda/NPC/mostri/campagna (conversione metrica coerente su tutti) ·
multilingua (5 lingue) · unità di misura · persistenza · level-up · immagini
(Hugging Face gratuito di default, OpenAI in alternativa) · export PDF ·
ambiente `.venv` dedicato con CUDA · containerizzazione Docker con GPU ·
**due modelli LLM locali supportati** (qwen2.5-7b-instruct, veloce/default, e
google/gemma-4-e4b, reasoning/più lento), selezionabili con `LLM_MODEL` nel
`.env` senza alcuna modifica di codice · **mappe da combattimento tattiche**
con griglia quadrata (oltre alle mappe di ambientazione).

**Da rifinire:**
- Precisione dell'abbinamento incantesimo↔livello (pescare gli incantesimi dal
  SRD via RAG con il loro livello corretto).
- Generazione immagini **locale** (diffusers) come backend `"local"`: il punto
  di aggancio in `image_gen.py` esiste già, manca l'implementazione.
- Confronto qualitativo (non solo di velocità) tra qwen2.5-7b e modelli con
  reasoning come google/gemma-4-e4b) a parità di prompt, non solo su
  velocità/affidabilità.
- Altri sistemi di gioco oltre a D&D 5e (l'architettura JSON è già predisposta).
