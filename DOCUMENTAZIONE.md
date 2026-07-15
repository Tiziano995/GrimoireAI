# GrimoireAI 0.2.5 — Documentazione del Progetto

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
| LLM locale | **LM Studio + qwen2.5-7b-instruct** | Generazione testo/JSON |
| Orchestrazione AI | **LangChain (LCEL)** | Catene e prompt |
| Embeddings | **BAAI/bge-m3** (HuggingFace) | Ricerca semantica multilingua |
| Vector DB | **ChromaDB** | Indice dei manuali |
| Validazione | **Pydantic v2** | Struttura degli output AI |
| PDF | **fpdf2** | Esportazione schede |
| Immagini | **OpenAI** (DALL·E 3 / gpt-image-1) | Ritratti e mappe (opzionale) |
| Config | **pydantic-settings** | Lettura del `.env` |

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
  prompt (genera già in metri/kg) + **rete di sicurezza** `convert_text()` che
  converte con regex eventuali "feet/pounds" rimasti (usa la convenzione D&D:
  5 piedi = 1,5 m → 30 ft = 9 m).
- **`storage.py`** (160 righe) — **persistenza**: salva/carica personaggi e
  campagne come JSON in `data/saves/`, con metadati per l'elenco. Permette di
  riprendere campagne e far crescere lo stesso PG (salvataggio sovrascritto sullo
  stesso id durante il level-up). Salva anche le immagini associate (ritratto,
  mappa).
- **`image_gen.py`** — ritratti (PG/NPC) e mappe via OpenAI. Endpoint esplicito
  `api.openai.com` per non essere intercettato da LM Studio. Restituisce byte
  PNG; gestisce sia DALL·E 3 (URL) sia gpt-image-1 (base64).
- **`pdf_export.py`** — esporta la scheda in PDF (fpdf2) con pulizia caratteri
  per compatibilità font.

---

## 8. STRATO FRONTEND — `frontend/`

### Infrastruttura
- **`_bootstrap.py`** — aggiunge la radice al `PYTHONPATH` (Streamlit avvia i
  file da `frontend/`).
- **`i18n.py`** (168 righe) — traduzioni dell'interfaccia in 5 lingue + funzione
  `t(chiave, lingua)` con ripiego su inglese.
- **`common.py`** — sidebar condivisa (lingua, sistema, **unità di misura**,
  stato manuali) e inizializzazione della sessione.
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

---

## 10. Come si avvia

```powershell
# 1. Avvia LM Studio con qwen2.5-7b-instruct (server su 127.0.0.1:1234)
# 2. (Una volta) indicizza il SRD:
python setup_srd.py
# 3. Avvia l'app:
python -m streamlit run frontend/Home.py
# 4. Apri http://localhost:8501
```

---

## 11. Stato e sviluppi futuri

**Fatto:** dati JSON D&D 5e · RAG a due livelli con SRD · generazione scheda/NPC/
mostri/campagna · multilingua (5 lingue) · unità di misura · persistenza ·
level-up · immagini (con chiave OpenAI) · export PDF.

**Da rifinire:**
- Precisione dell'abbinamento incantesimo↔livello (pescare gli incantesimi dal
  SRD via RAG con il loro livello corretto).
- Generazione immagini **locale** (Stable Diffusion / ComfyUI) come alternativa
  gratuita a OpenAI.
- Altri sistemi di gioco oltre a D&D 5e (l'architettura JSON è già predisposta).
