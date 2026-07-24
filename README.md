GrimoireAI — Capstone Project Epicode — Modulo 6 — Generative AI & FullStack Data Science

Descrizione del Progetto
GrimoireAI è un'applicazione web basata su intelligenza artificiale, progettata per supportare giocatori e Dungeon Master nei giochi di ruolo da tavolo. Al momento il progetto è focalizzato su Dungeons & Dragons 5ª edizione, con l'obiettivo di estendersi in futuro ad altri sistemi GDR. L'applicazione permette di caricare manuali in formato PDF e interagire con un assistente AI che li indicizza semanticamente (RAG multilingua) e li utilizza come base di conoscenza per generare contenuti di gioco meccanicamente corretti, non inventati: le regole (progressione incantesimi, capacità per livello, slot) vengono lette da dati strutturati, mentre l'AI genera le descrizioni ancorandole ai manuali caricati.

Problema che Risolve
I manuali GDR sono spesso scritti in inglese, complessi e lunghi centinaia di pagine. I nuovi giocatori faticano a orientarsi tra regole, incantesimi e meccaniche di gioco, e i contenuti generati da un'AI generica spesso violano le regole del sistema. GrimoireAI risolve entrambi i problemi: è un tutor sempre disponibile che risponde a domande sui manuali caricati, e un generatore di contenuti che rispetta le regole meccaniche di D&D 5e invece di improvvisarle.

Profilo Dungeon Master
Il Dungeon Master genera campagne complete (ambientazione, fazioni, villain, colpi di scena, sessioni pianificate) con un bestiario bilanciato sul numero e livello dei giocatori, crea PNG con narrativa e blocco statistiche, genera mostri per un dato Grado di Sfida, e genera due tipi di mappa: mappe di ambientazione panoramiche e mappe tattiche da combattimento con griglia quadrata per il movimento, pensate per l'uso reale al tavolo.

Profilo Giocatore
Il giocatore crea una scheda personaggio completa (razza, classe, sottoclasse, livello, allineamento) con incantesimi, capacità e slot calcolati esattamente dalle tabelle di regole — non generati liberamente dall'AI — e può far evolvere lo stesso personaggio con il level-up, conservandone l'identità (nome, storia, caratteristiche). Include un consulente di incantesimi via RAG, la generazione del ritratto del personaggio e l'esportazione della scheda completa in PDF.

Funzionalità Condivise
Entrambi i profili condividono la libreria dei manuali caricati (indicizzazione RAG a due livelli: un manuale SRD di base sempre disponibile più i manuali personali dell'utente, con ricerca cross-linguale), un chatbot conversazionale con memoria della sessione e citazione delle fonti, la consultazione dei PDF originali pagina per pagina con ricerca testuale, interfaccia in 5 lingue e sistema di unità di misura imperiale/metrico configurabile.

Tecnologie Utilizzate
Python 3.13 come linguaggio principale
LangChain (LCEL) per l'orchestrazione RAG e la memoria conversazionale
LM Studio per l'inferenza LLM in locale (modelli qwen2.5-7b-instruct e google/gemma-4-e4b), con OpenAI come backend cloud alternativo
BAAI/bge-m3 per gli embeddings multilingua e ChromaDB come database vettoriale
Pydantic v2 per la validazione strutturata dell'output dell'AI, con retry automatico sui modelli locali più piccoli
Hugging Face Inference API (FLUX.1-schnell) per la generazione di immagini, con OpenAI (gpt-image) come backend alternativo
Streamlit per l'interfaccia utente
Docker con supporto GPU (CUDA) per la containerizzazione e il deploy

Obiettivo Finale
Costruire un prodotto AI end-to-end containerizzato e pronto al deploy, che dimostri competenze fullstack nell'intelligenza artificiale generativa applicata a un dominio reale e ben definito, con particolare attenzione alla correttezza meccanica dei contenuti generati — non solo alla loro plausibilità narrativa.
