GrimoireAI - Assistente AI per giochi di ruolo da tavolo (D&D 5e)
GrimoireAI è un'applicazione web che affianca giocatori e Dungeon Master di D&D 5e nella preparazione delle sessioni. L'utente carica i propri manuali in PDF e l'intelligenza artificiale li usa come fonte per generare schede personaggio, PNG, mostri e campagne meccanicamente corretti e coerenti con le regole, invece di inventarli. Gira interamente in locale tramite LM Studio: nessun dato dei manuali lascia il computer.

==================================================================================================================================
Scenario del progetto
==================================================================================================================================
GrimoireAI implementa una pipeline RAG (Retrieval-Augmented Generation) applicata alla generazione di contenuti di gioco strutturati:
- caricamento dei manuali PDF dell'utente e indicizzazione semantica (embeddings multilingua + ChromaDB)
- separazione netta tra struttura e contenuto: le regole meccaniche (progressione incantesimi, feature per livello, slot) vengono lette da dati JSON, non inventate dal modello
- generazione validata: ogni output dell'AI è forzato in uno schema Pydantic, con retry automatico se la validazione fallisce
- generazione di ritratti e mappe fantasy (Hugging Face Inference API o OpenAI)
- persistenza di personaggi e campagne su disco, con evoluzione del PG tramite level-up
- interfaccia multilingua (5 lingue) con doppio sistema di unità di misura (imperiale/metrico)

Il progetto è pensato per essere riproducibile ovunque: con Docker basta un solo comando per avviare l'intera applicazione senza configurare manualmente Python, CUDA o le dipendenze.

==================================================================================================================================
Struttura del progetto
==================================================================================================================================
GrimoireAI/
    ├── frontend/
    │   ├── Home.py                    # Entry point Streamlit
    │   ├── _bootstrap.py              # Aggiunge la radice del progetto al PYTHONPATH
    │   ├── common.py                  # Sidebar condivisa, helper (spinner, card, selettori)
    │   ├── i18n.py                    # Traduzioni dell'interfaccia (5 lingue)
    │   ├── style.py                   # Tema grafico "pergamena"
    │   └── pages/
    │       ├── 1_Libreria.py          # Caricamento manuali PDF
    │       ├── 2_Dungeon_Master.py    # Campagna, NPC, Mostri, Mappa
    │       ├── 3_Giocatore.py         # Scheda personaggio, level-up, incantesimi
    │       ├── 4_Chat.py              # Chat libera sui manuali con cronologia
    │       └── 5_Consulta.py          # Sfoglia i PDF nella loro impaginazione originale
    ├── rag/
    │   ├── config.py                  # Lettura tipizzata del .env (pydantic-settings)
    │   ├── llm.py                     # Client LLM (LM Studio locale oppure OpenAI)
    │   ├── embeddings.py              # Modello BAAI/bge-m3 (embeddings multilingua)
    │   ├── vectorstore.py             # ChromaDB a due livelli: SRD di base + manuali di sessione
    │   ├── ingestion.py                # Parsing PDF -> chunking -> indicizzazione
    │   └── chain.py                    # Catena conversazionale RAG per la chat
    ├── schemas/                        # Contratti Pydantic dell'output dell'AI
    │   ├── character_sheet.py
    │   ├── npc.py
    │   ├── monster.py
    │   └── campaign.py
    ├── services/                       # Logica di generazione e persistenza
    │   ├── structured.py               # Motore JSON -> Pydantic con retry e parsing robusto
    │   ├── character_sheet.py           # Generazione e level-up della scheda PG
    │   ├── npc.py                       # Generazione NPC (narrativa + stat block)
    │   ├── monster.py                   # Generazione mostri bilanciati per Grado di Sfida
    │   ├── campaign.py                  # Generazione campagne con bestiario bilanciato
    │   ├── spell_advisor.py             # Consulente incantesimi via RAG
    │   ├── units.py                     # Conversione unità imperiale/metrico
    │   ├── storage.py                   # Salvataggio/caricamento personaggi e campagne
    │   ├── image_gen.py                 # Ritratti e mappe (Hugging Face / OpenAI)
    │   ├── manual_reader.py             # Rendering pagine PDF per la Consulta
    │   ├── pdf_export.py                # Esportazione scheda personaggio in PDF
    │   └── _common.py                   # Helper condivisi tra i generatori
    ├── data/
    │   ├── loader.py                    # Ponte tra i JSON di regole e il codice
    │   ├── systems/dnd5e/*.json         # Classi, razze, sottoclassi, allineamenti D&D 5e
    │   ├── manuals/srd/                 # Manuale SRD open-source (incluso nell'immagine)
    │   ├── manuals/uploaded/            # PDF caricati dall'utente (volume, non versionato)
    │   ├── vectorstores/                # Indice ChromaDB (volume, generato a runtime)
    │   └── saves/                       # Personaggi e campagne salvati (volume)
    ├── setup_srd.py                     # Script one-shot: indicizza il SRD di base
    ├── Dockerfile
    ├── docker-compose.yml
    ├── .dockerignore
    ├── .env.example                     # Template di configurazione
    ├── requirements.txt
    └── README.md

==================================================================================================================================
Descrizione dettagliata delle sezioni
==================================================================================================================================

==================================================================================================================================
## Livello 1: Dati — le regole di gioco come JSON, non come testo
Obiettivo: garantire la correttezza meccanica separando "quanti incantesimi/che livello/quali capacità" dal contenuto descrittivo.
==================================================================================================================================

Passaggi implementati:
- Classi, razze, sottoclassi e allineamenti di D&D 5e codificati in file JSON, con ogni nome tradotto in 5 lingue
- Tabelle di progressione incantesimi riutilizzabili (incantatore completo, mezzo incantatore, Pact Magic del Warlock)
- `data/loader.py` carica i JSON una sola volta (cache) ed espone funzioni pulite: risoluzione nomi multilingua, feature cumulative per livello, riepilogo esatto degli incantesimi disponibili a un dato livello

Risultato: per "Mago livello 5" il sistema conosce esattamente slot, trucchetti e livello massimo di incantesimo, senza doverlo chiedere all'AI.

==================================================================================================================================
## Livello 2: RAG — ricerca semantica nei manuali
Obiettivo: recuperare dai PDF le descrizioni testuali (incantesimi, capacità, lore) da iniettare nel prompt.
==================================================================================================================================

Architettura a due livelli:
- collection di base `base_srd`: il manuale SRD open-source, indicizzato una volta, condiviso da tutte le sessioni
- collection per sessione `session_<id>`: i manuali caricati dall'utente, con priorità sulla base

Passaggi implementati:
- Parsing PDF (pypdf) e suddivisione in chunk sovrapposti che rispettano la struttura del testo
- Embeddings multilingua (BAAI/bge-m3): una domanda in italiano trova paragrafi in un manuale inglese
- Ricerca che interroga prima i manuali utente poi il SRD, unendo i risultati senza duplicati
- Catena conversazionale LCEL per la chat: riformula la domanda con la cronologia, cerca, risponde citando le fonti

Risultato: il programma non è mai "vuoto" (il SRD è sempre disponibile) e i manuali personali arricchiscono e hanno priorità.

==================================================================================================================================
## Livello 3: Schemas e generazione strutturata
Obiettivo: forzare l'output del modello linguistico in una struttura valida, gestendo i difetti dei modelli locali piccoli.
==================================================================================================================================

Passaggi implementati:
- Schemi Pydantic (CharacterSheet, NPC, Monster, Campaign) che definiscono la struttura esatta attesa
- Un "modello da compilare" con segnaposto descrittivi al posto dello schema JSON formale, che i modelli piccoli tendono a ricopiare invece di usare
- Pulizia della risposta: rimozione dei blocchi di ragionamento (`<think>...</think>`), estrazione del JSON da eventuale testo/fence markdown attorno, rimozione di wrapper a chiave singola
- Retry con feedback: se la validazione Pydantic fallisce, l'errore viene rimostrato al modello fino a 3 tentativi

Risultato: generazione robusta anche con modelli locali da 7-9B parametri, che normalmente romperebbero un parser JSON ingenuo.

==================================================================================================================================
## Livello 4: Services — generazione, unità di misura, persistenza, immagini
Obiettivo: orchestrare dati, RAG e schema in funzionalità complete e conservare il lavoro dell'utente.
==================================================================================================================================

Passaggi implementati:
- Generatori dedicati per scheda personaggio (con level-up che conserva l'identità del PG), NPC, mostri e campagne (con bestiario bilanciato sul numero e livello dei giocatori)
- Sistema di unità di misura a doppio meccanismo: istruzione nel prompt (genera già in metri/kg) più una rete di sicurezza a regex che converte eventuali unità imperiali rimaste
- Persistenza di personaggi e campagne come JSON su disco, con salvataggio delle immagini associate
- Generazione immagini multi-backend: Hugging Face Inference API (FLUX.1-schnell, gratuito) come default, OpenAI come alternativa a pagamento, con gestione dedicata degli errori di rate limit

Risultato: un flusso completo dalla generazione al salvataggio, senza perdere lavoro tra una sessione e l'altra.

==================================================================================================================================
## Livello 5: Frontend — interfaccia Streamlit multilingua
Obiettivo: offrire un'interfaccia coerente in 5 lingue su tutte le pagine dell'applicazione.
==================================================================================================================================

Pagine implementate:
- Home: scelta lingua/sistema di gioco e navigazione
- Libreria: caricamento dei manuali PDF dell'utente
- Giocatore: scheda personaggio, incantesimi, ritratto, salvataggio, level-up, export PDF
- Dungeon Master: campagna, NPC, mostri, mappa
- Chat: conversazione libera sui manuali con citazione delle fonti
- Consulta: i PDF originali sfogliabili pagina per pagina, con ricerca testuale

Risultato: cambiando lingua nella sidebar, etichette, selettori e contenuti generati si adattano tutti insieme.

==================================================================================================================================
Guida all'Esecuzione
==================================================================================================================================
1. Requisiti di sistema
- LM Studio installato e avviato, con uno dei due modelli locali supportati caricato: qwen2.5-7b-instruct (consigliato, veloce, senza reasoning) oppure google/gemma-4-e4b (reasoning integrato, più lento); si sceglie con LLM_MODEL nel .env, senza modifiche di codice
- Per l'esecuzione con Docker: Docker Desktop con backend WSL2 e supporto GPU attivo, driver NVIDIA aggiornati
- Un token Hugging Face gratuito per la generazione immagini (huggingface.co/settings/tokens), oppure una chiave OpenAI in alternativa

2. Configurazione
Copiare il file .env.example in .env e compilare i valori (modello LLM, token Hugging Face):

    cp .env.example .env

3a. Avvio in locale (senza Docker)

    python -m venv .venv
    .venv\Scripts\activate
    pip install torch --index-url https://download.pytorch.org/whl/cu128
    pip install -r requirements.txt
    python setup_srd.py
    python -m streamlit run frontend/Home.py

3b. Avvio con Docker
Eseguire nella cartella del progetto (LM Studio resta avviato sull'host, il container lo raggiunge automaticamente):

    docker compose up --build

Se la GPU non viene rilevata da Docker Compose, verificare il supporto GPU di Docker Desktop oppure avviare con:

    docker run --gpus all -p 8501:8501 --env-file .env grimoireai

Servizio disponibile:
- Applicazione Streamlit: http://localhost:8501

Per fermare:

    docker compose down

4. Primo avvio
Al primo avvio indicizzare il manuale SRD di base (una sola volta; non necessario se già presente in data/vectorstores):

    python setup_srd.py

==================================================================================================================================
Risultati ottenuti
==================================================================================================================================
| Livello | Componente               | Output                                                          |
|---------|--------------------------|------------------------------------------------------------------|
| 1       | Dati JSON D&D 5e         | Regole meccaniche esatte per classi, razze, incantesimi          |
| 2       | RAG a due livelli        | Ricerca semantica multilingua su SRD + manuali dell'utente       |
| 3       | Generazione strutturata  | Output validato Pydantic con retry, robusto sui modelli locali   |
| 4       | Services                 | Schede, NPC, mostri, campagne, ritratti/mappe, persistenza       |
| 5       | Frontend                 | Applicazione Streamlit multilingua e multipagina                 |

==================================================================================================================================
Note tecniche
- La scelta del modello LLM locale è vincolata dalla VRAM disponibile: modelli "reasoning" (es. qwen3.5-9b) consumano il budget di token nel ragionamento e possono restituire output vuoto o saturare la GPU insieme agli embeddings; un modello instruct senza reasoning è la scelta più affidabile per la generazione strutturata.
- Le unità di misura usano la convenzione D&D per i numeri tondi (5 piedi = 1,5 m) invece del fattore di conversione letterale, per restare coerenti con i manuali in versione metrica.
- Il livello Immagini è l'unica funzionalità che comunica con un servizio esterno (Hugging Face o OpenAI): riceve solo il prompt testuale generato dall'AI, mai il contenuto dei manuali.
- I dati generati a runtime (indice vettoriale, personaggi/campagne salvati, manuali caricati) persistono tramite volumi Docker e sopravvivono al riavvio dei container.

Tecnologie utilizzate
| Tecnologia              | Utilizzo                                                          |
|-------------------------|--------------------------------------------------------------------|
| Streamlit                | Interfaccia web multipagina e multilingua                          |
| LangChain (LCEL)         | Orchestrazione RAG, catena conversazionale                         |
| LM Studio / OpenAI       | Backend del modello linguistico (locale o cloud)                   |
| BAAI/bge-m3               | Embeddings multilingua per la ricerca semantica                    |
| ChromaDB                 | Database vettoriale (indice SRD + manuali di sessione)             |
| Pydantic v2               | Validazione strutturata dell'output dell'AI                        |
| Hugging Face Inference API | Generazione immagini (FLUX.1-schnell), backend predefinito       |
| OpenAI API                | Generazione immagini alternativa (gpt-image)                       |
| pypdf / PyMuPDF            | Estrazione testo e rendering pagine PDF                            |
| fpdf2                      | Esportazione della scheda personaggio in PDF                       |
| Docker / Docker Compose    | Containerizzazione con supporto GPU CUDA                           |

==================================================================================================================================

Sviluppato da: Tiziano Russo
