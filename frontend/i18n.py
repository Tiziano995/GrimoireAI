# =============================================================================
# FRONTEND/I18N.PY — Traduzioni dell'interfaccia (multilingua)
# =============================================================================
# I DATI di gioco sono già multilingua (data/loader). Qui traduciamo le
# ETICHETTE dell'interfaccia (titoli, bottoni, messaggi).
#
# Uso:  from frontend.i18n import t
#       t("save", lang)   →  "Salva" / "Save" / ...
#
# Se una chiave manca in una lingua, si ripiega su inglese, poi sulla chiave.
# =============================================================================

# Lingue supportate dall'interfaccia (nome mostrato all'utente).
SUPPORTED_LANGUAGES = ["Italiano", "English", "Español", "Français", "Deutsch"]

# Sistemi di gioco supportati (per ora solo D&D 5e).
SUPPORTED_SYSTEMS = ["D&D 5e"]

# Mappa nome lingua → codice usato nei dizionari sottostanti.
_LANG = {
    "Italiano": "it", "English": "en", "Español": "es",
    "Français": "fr", "Deutsch": "de",
}

# -----------------------------------------------------------------------------
# DIZIONARIO DELLE TRADUZIONI
# Ogni chiave: { it, en, es, fr, de }
# -----------------------------------------------------------------------------
TR = {
    # --- Generali ---
    "app_tagline": {
        "it": "Il tuo compagno AI per i giochi di ruolo da tavolo",
        "en": "Your AI companion for tabletop role-playing games",
        "es": "Tu compañero de IA para juegos de rol de mesa",
        "fr": "Votre compagnon IA pour les jeux de rôle sur table",
        "de": "Dein KI-Begleiter für Pen-&-Paper-Rollenspiele",
    },
    "language": {"it": "Lingua", "en": "Language", "es": "Idioma", "fr": "Langue", "de": "Sprache"},
    "system": {"it": "Sistema di gioco", "en": "Game system", "es": "Sistema de juego", "fr": "Système de jeu", "de": "Spielsystem"},
    "unit_system": {"it": "Unità di misura", "en": "Units", "es": "Unidades", "fr": "Unités", "de": "Einheiten"},
    "unit_imperial": {"it": "Imperiale (piedi, libbre)", "en": "Imperial (feet, pounds)", "es": "Imperial (pies, libras)", "fr": "Impérial (pieds, livres)", "de": "Imperial (Fuß, Pfund)"},
    "unit_metric": {"it": "Metrico (metri, kg)", "en": "Metric (meters, kg)", "es": "Métrico (metros, kg)", "fr": "Métrique (mètres, kg)", "de": "Metrisch (Meter, kg)"},
    "loading": {"it": "Generazione in corso...", "en": "Generating...", "es": "Generando...", "fr": "Génération...", "de": "Wird generiert..."},
    "error": {"it": "Errore", "en": "Error", "es": "Error", "fr": "Erreur", "de": "Fehler"},
    "level": {"it": "Livello", "en": "Level", "es": "Nivel", "fr": "Niveau", "de": "Stufe"},
    "optional": {"it": "(opzionale)", "en": "(optional)", "es": "(opcional)", "fr": "(facultatif)", "de": "(optional)"},
    "none_option": {"it": "Nessuna", "en": "None", "es": "Ninguna", "fr": "Aucune", "de": "Keine"},
    "custom_option": {"it": "Altro (personalizzato)", "en": "Other (custom)", "es": "Otro (personalizado)", "fr": "Autre (personnalisé)", "de": "Andere (benutzerdefiniert)"},

    # --- Home ---
    "home_welcome": {"it": "Benvenuto in GrimoireAI", "en": "Welcome to GrimoireAI", "es": "Bienvenido a GrimoireAI", "fr": "Bienvenue dans GrimoireAI", "de": "Willkommen bei GrimoireAI"},
    "home_choose": {"it": "Scegli lingua e sistema, poi esplora gli strumenti dal menu laterale.", "en": "Choose your language and system, then explore the tools from the sidebar.", "es": "Elige idioma y sistema, luego explora las herramientas en la barra lateral.", "fr": "Choisissez langue et système, puis explorez les outils dans la barre latérale.", "de": "Wähle Sprache und System und erkunde die Werkzeuge in der Seitenleiste."},
    "session_ready": {"it": "Sessione pronta. Usa il menu a sinistra per iniziare.", "en": "Session ready. Use the left menu to begin.", "es": "Sesión lista. Usa el menú de la izquierda para empezar.", "fr": "Session prête. Utilisez le menu de gauche pour commencer.", "de": "Sitzung bereit. Nutze das linke Menü zum Starten."},
    "nav_library": {"it": "📚 Libreria", "en": "📚 Library", "es": "📚 Biblioteca", "fr": "📚 Bibliothèque", "de": "📚 Bibliothek"},
    "nav_dm": {"it": "🧙 Dungeon Master", "en": "🧙 Dungeon Master", "es": "🧙 Dungeon Master", "fr": "🧙 Maître du Donjon", "de": "🧙 Spielleiter"},
    "nav_player": {"it": "⚔️ Giocatore", "en": "⚔️ Player", "es": "⚔️ Jugador", "fr": "⚔️ Joueur", "de": "⚔️ Spieler"},
    "nav_chat": {"it": "💬 Chat", "en": "💬 Chat", "es": "💬 Chat", "fr": "💬 Chat", "de": "💬 Chat"},

    # --- Libreria ---
    "library_title": {"it": "📚 Libreria dei Manuali", "en": "📚 Manual Library", "es": "📚 Biblioteca de Manuales", "fr": "📚 Bibliothèque de Manuels", "de": "📚 Handbuch-Bibliothek"},
    "library_desc": {"it": "Carica i tuoi manuali in PDF. L'AI li userà come fonte per generare contenuti accurati.", "en": "Upload your PDF manuals. The AI will use them as a source for accurate content.", "es": "Sube tus manuales en PDF. La IA los usará como fuente para contenido preciso.", "fr": "Téléversez vos manuels PDF. L'IA les utilisera comme source pour un contenu précis.", "de": "Lade deine PDF-Handbücher hoch. Die KI nutzt sie als Quelle für genaue Inhalte."},
    "upload_pdf": {"it": "Carica un manuale PDF", "en": "Upload a PDF manual", "es": "Sube un manual PDF", "fr": "Téléverser un manuel PDF", "de": "PDF-Handbuch hochladen"},
    "processing": {"it": "Elaborazione del manuale...", "en": "Processing manual...", "es": "Procesando manual...", "fr": "Traitement du manuel...", "de": "Handbuch wird verarbeitet..."},
    "indexed_ok": {"it": "Manuale indicizzato", "en": "Manual indexed", "es": "Manual indexado", "fr": "Manuel indexé", "de": "Handbuch indiziert"},
    "uploaded_manuals": {"it": "Manuali caricati in questa sessione", "en": "Manuals uploaded this session", "es": "Manuales subidos en esta sesión", "fr": "Manuels téléversés cette session", "de": "In dieser Sitzung hochgeladene Handbücher"},
    "reset_session": {"it": "Azzera i manuali della sessione", "en": "Reset session manuals", "es": "Restablecer manuales de la sesión", "fr": "Réinitialiser les manuels de la session", "de": "Sitzungshandbücher zurücksetzen"},

    # --- Avvisi manuali ---
    "manuals_available": {"it": "Manuali disponibili", "en": "Available manuals", "es": "Manuales disponibles", "fr": "Manuels disponibles", "de": "Verfügbare Handbücher"},
    "no_manuals": {"it": "Nessun manuale caricato. I contenuti useranno il SRD di base o le conoscenze generali.", "en": "No manuals loaded. Content will use the base SRD or general knowledge.", "es": "Sin manuales cargados. El contenido usará el SRD base o conocimiento general.", "fr": "Aucun manuel chargé. Le contenu utilisera le SRD de base ou les connaissances générales.", "de": "Keine Handbücher geladen. Inhalte nutzen das Basis-SRD oder Allgemeinwissen."},

    # --- Giocatore ---
    "player_title": {"it": "⚔️ Strumenti del Giocatore", "en": "⚔️ Player Tools", "es": "⚔️ Herramientas del Jugador", "fr": "⚔️ Outils du Joueur", "de": "⚔️ Spieler-Werkzeuge"},
    "tab_character": {"it": "📋 Scheda Personaggio", "en": "📋 Character Sheet", "es": "📋 Hoja de Personaje", "fr": "📋 Fiche de Personnage", "de": "📋 Charakterbogen"},
    "tab_spells": {"it": "✨ Consulente Incantesimi", "en": "✨ Spell Advisor", "es": "✨ Consejero de Hechizos", "fr": "✨ Conseiller en Sorts", "de": "✨ Zauber-Berater"},
    "race": {"it": "Razza", "en": "Race", "es": "Raza", "fr": "Race", "de": "Volk"},
    "class": {"it": "Classe", "en": "Class", "es": "Clase", "fr": "Classe", "de": "Klasse"},
    "subclass": {"it": "Sottoclasse", "en": "Subclass", "es": "Subclase", "fr": "Sous-classe", "de": "Unterklasse"},
    "alignment": {"it": "Allineamento", "en": "Alignment", "es": "Alineamiento", "fr": "Alignement", "de": "Gesinnung"},
    "notes": {"it": "Note aggiuntive sul personaggio", "en": "Additional character notes", "es": "Notas adicionales del personaje", "fr": "Notes supplémentaires sur le personnage", "de": "Zusätzliche Charakternotizen"},
    "generate_character": {"it": "✨ Genera Scheda", "en": "✨ Generate Sheet", "es": "✨ Generar Hoja", "fr": "✨ Générer la Fiche", "de": "✨ Bogen generieren"},
    "abilities": {"it": "Caratteristiche", "en": "Abilities", "es": "Características", "fr": "Caractéristiques", "de": "Attribute"},
    "class_features": {"it": "Capacità di Classe", "en": "Class Features", "es": "Rasgos de Clase", "fr": "Aptitudes de Classe", "de": "Klassenmerkmale"},
    "racial_traits": {"it": "Tratti Razziali", "en": "Racial Traits", "es": "Rasgos Raciales", "fr": "Traits Raciaux", "de": "Volksmerkmale"},
    "proficiencies": {"it": "Competenze", "en": "Proficiencies", "es": "Competencias", "fr": "Maîtrises", "de": "Übungen"},
    "skills": {"it": "Abilità", "en": "Skills", "es": "Habilidades", "fr": "Compétences", "de": "Fertigkeiten"},
    "spells": {"it": "Incantesimi", "en": "Spells", "es": "Hechizos", "fr": "Sorts", "de": "Zauber"},
    "cantrips": {"it": "Trucchetti", "en": "Cantrips", "es": "Trucos", "fr": "Tours de magie", "de": "Zaubertricks"},
    "equipment": {"it": "Equipaggiamento", "en": "Equipment", "es": "Equipo", "fr": "Équipement", "de": "Ausrüstung"},
    "backstory": {"it": "Storia", "en": "Backstory", "es": "Historia", "fr": "Histoire", "de": "Hintergrund"},
    "spell_question": {"it": "Domanda sugli incantesimi", "en": "Spell question", "es": "Pregunta sobre hechizos", "fr": "Question sur les sorts", "de": "Frage zu Zaubern"},
    "consult": {"it": "🔍 Consulta", "en": "🔍 Consult", "es": "🔍 Consultar", "fr": "🔍 Consulter", "de": "🔍 Nachschlagen"},

    # --- Dungeon Master ---
    "dm_title": {"it": "🧙 Strumenti del Dungeon Master", "en": "🧙 Dungeon Master Tools", "es": "🧙 Herramientas del DM", "fr": "🧙 Outils du Maître", "de": "🧙 Spielleiter-Werkzeuge"},
    "tab_campaign": {"it": "🗺️ Campagna", "en": "🗺️ Campaign", "es": "🗺️ Campaña", "fr": "🗺️ Campagne", "de": "🗺️ Kampagne"},
    "tab_npc": {"it": "👤 NPC", "en": "👤 NPC", "es": "👤 PNJ", "fr": "👤 PNJ", "de": "👤 NSC"},
    "campaign_brief": {"it": "Descrivi la campagna", "en": "Describe the campaign", "es": "Describe la campaña", "fr": "Décrivez la campagne", "de": "Beschreibe die Kampagne"},
    "num_sessions": {"it": "Numero di sessioni", "en": "Number of sessions", "es": "Número de sesiones", "fr": "Nombre de séances", "de": "Anzahl der Sitzungen"},
    "generate_campaign": {"it": "✨ Genera Campagna", "en": "✨ Generate Campaign", "es": "✨ Generar Campaña", "fr": "✨ Générer la Campagne", "de": "✨ Kampagne generieren"},
    "npc_brief": {"it": "Descrivi l'NPC", "en": "Describe the NPC", "es": "Describe el PNJ", "fr": "Décrivez le PNJ", "de": "Beschreibe den NSC"},
    "generate_npc": {"it": "✨ Genera NPC", "en": "✨ Generate NPC", "es": "✨ Generar PNJ", "fr": "✨ Générer le PNJ", "de": "✨ NSC generieren"},
    "setting": {"it": "Ambientazione", "en": "Setting", "es": "Ambientación", "fr": "Cadre", "de": "Schauplatz"},
    "plot_hook": {"it": "Aggancio narrativo", "en": "Plot hook", "es": "Gancho argumental", "fr": "Accroche", "de": "Aufhänger"},
    "factions": {"it": "Fazioni", "en": "Factions", "es": "Facciones", "fr": "Factions", "de": "Fraktionen"},
    "villain": {"it": "Antagonista", "en": "Villain", "es": "Villano", "fr": "Antagoniste", "de": "Schurke"},
    "twists": {"it": "Colpi di scena", "en": "Twists", "es": "Giros", "fr": "Rebondissements", "de": "Wendungen"},
    "sessions": {"it": "Sessioni", "en": "Sessions", "es": "Sesiones", "fr": "Séances", "de": "Sitzungen"},
    "appearance": {"it": "Aspetto", "en": "Appearance", "es": "Apariencia", "fr": "Apparence", "de": "Aussehen"},
    "personality": {"it": "Personalità", "en": "Personality", "es": "Personalidad", "fr": "Personnalité", "de": "Persönlichkeit"},
    "motivation": {"it": "Motivazione", "en": "Motivation", "es": "Motivación", "fr": "Motivation", "de": "Motivation"},
    "secret": {"it": "Segreto", "en": "Secret", "es": "Secreto", "fr": "Secret", "de": "Geheimnis"},
    "stat_block": {"it": "Blocco Statistiche", "en": "Stat Block", "es": "Bloque de Estadísticas", "fr": "Bloc de Stats", "de": "Statblock"},

    # --- Chat ---
    "chat_title": {"it": "💬 Chat con i Manuali", "en": "💬 Chat with Your Manuals", "es": "💬 Chat con tus Manuales", "fr": "💬 Discuter avec vos Manuels", "de": "💬 Chat mit deinen Handbüchern"},
    "chat_desc": {"it": "Fai domande sulle regole: l'AI risponde basandosi sui manuali disponibili.", "en": "Ask about the rules: the AI answers based on the available manuals.", "es": "Pregunta sobre las reglas: la IA responde según los manuales disponibles.", "fr": "Posez des questions sur les règles : l'IA répond selon les manuels disponibles.", "de": "Stelle Fragen zu den Regeln: Die KI antwortet anhand der verfügbaren Handbücher."},
    "chat_placeholder": {"it": "Scrivi la tua domanda...", "en": "Type your question...", "es": "Escribe tu pregunta...", "fr": "Écrivez votre question...", "de": "Schreibe deine Frage..."},
    "new_chat": {"it": "🗑️ Nuova chat", "en": "🗑️ New chat", "es": "🗑️ Nuevo chat", "fr": "🗑️ Nouveau chat", "de": "🗑️ Neuer Chat"},
    "sources": {"it": "📄 Fonti dai manuali", "en": "📄 Sources from manuals", "es": "📄 Fuentes de los manuales", "fr": "📄 Sources des manuels", "de": "📄 Quellen aus Handbüchern"},
    "export_pdf": {"it": "📄 Esporta in PDF", "en": "📄 Export to PDF", "es": "📄 Exportar a PDF", "fr": "📄 Exporter en PDF", "de": "📄 Als PDF exportieren"},

    # --- Immagini ---
    "generate_portrait": {"it": "🎨 Genera Ritratto", "en": "🎨 Generate Portrait", "es": "🎨 Generar Retrato", "fr": "🎨 Générer le Portrait", "de": "🎨 Porträt generieren"},
    "generate_map": {"it": "🗺️ Genera Mappa", "en": "🗺️ Generate Map", "es": "🗺️ Generar Mapa", "fr": "🗺️ Générer la Carte", "de": "🗺️ Karte generieren"},
    "map_description": {"it": "Descrivi la mappa", "en": "Describe the map", "es": "Describe el mapa", "fr": "Décrivez la carte", "de": "Beschreibe die Karte"},
    "map_type": {"it": "Tipo di mappa", "en": "Map type", "es": "Tipo de mapa", "fr": "Type de carte", "de": "Kartentyp"},
    "map_type_region": {"it": "🏞️ Ambientazione", "en": "🏞️ Region", "es": "🏞️ Ambientación", "fr": "🏞️ Ambiance", "de": "🏞️ Umgebung"},
    "map_type_battle": {"it": "⚔️ Combattimento (con griglia)", "en": "⚔️ Battle (with grid)", "es": "⚔️ Combate (con cuadrícula)", "fr": "⚔️ Combat (avec grille)", "de": "⚔️ Kampf (mit Raster)"},
    "openai_required": {"it": "Per generare immagini configura nel file .env la chiave del backend scelto: HF_TOKEN (Hugging Face) o OPENAI_API_KEY (OpenAI).", "en": "To generate images set the key for your backend in the .env file: HF_TOKEN (Hugging Face) or OPENAI_API_KEY (OpenAI).", "es": "Para generar imágenes configura en el archivo .env la clave del backend elegido: HF_TOKEN (Hugging Face) u OPENAI_API_KEY (OpenAI).", "fr": "Pour générer des images, configurez dans le fichier .env la clé du backend choisi : HF_TOKEN (Hugging Face) ou OPENAI_API_KEY (OpenAI).", "de": "Zum Generieren von Bildern den Schlüssel des gewählten Backends in der .env-Datei setzen: HF_TOKEN (Hugging Face) oder OPENAI_API_KEY (OpenAI)."},

    # --- Mostri ---
    "tab_monster": {"it": "🐉 Mostri", "en": "🐉 Monsters", "es": "🐉 Monstruos", "fr": "🐉 Monstres", "de": "🐉 Monster"},
    "tab_map": {"it": "🗺️ Mappa", "en": "🗺️ Map", "es": "🗺️ Mapa", "fr": "🗺️ Carte", "de": "🗺️ Karte"},
    "monster_brief": {"it": "Descrivi il mostro", "en": "Describe the monster", "es": "Describe el monstruo", "fr": "Décrivez le monstre", "de": "Beschreibe das Monster"},
    "generate_monster": {"it": "🐉 Genera Mostro", "en": "🐉 Generate Monster", "es": "🐉 Generar Monstruo", "fr": "🐉 Générer le Monstre", "de": "🐉 Monster generieren"},
    "challenge_rating": {"it": "Grado di Sfida (CR)", "en": "Challenge Rating (CR)", "es": "Nivel de Desafío (CR)", "fr": "Facteur de Puissance (FP)", "de": "Herausforderungsgrad (HG)"},
    "creature_type": {"it": "Tipo di creatura", "en": "Creature type", "es": "Tipo de criatura", "fr": "Type de créature", "de": "Kreaturentyp"},
    "tactics": {"it": "Tattiche", "en": "Tactics", "es": "Tácticas", "fr": "Tactiques", "de": "Taktik"},
    "bestiary": {"it": "Bestiario", "en": "Bestiary", "es": "Bestiario", "fr": "Bestiaire", "de": "Bestiarium"},

    # --- Parametri campagna (gruppo) ---
    "num_players": {"it": "Numero di giocatori", "en": "Number of players", "es": "Número de jugadores", "fr": "Nombre de joueurs", "de": "Anzahl der Spieler"},
    "party_level": {"it": "Livello del gruppo", "en": "Party level", "es": "Nivel del grupo", "fr": "Niveau du groupe", "de": "Gruppenstufe"},
    "num_monsters": {"it": "Numero di mostri", "en": "Number of monsters", "es": "Número de monstruos", "fr": "Nombre de monstres", "de": "Anzahl der Monster"},

    # --- Persistenza ---
    "save": {"it": "💾 Salva", "en": "💾 Save", "es": "💾 Guardar", "fr": "💾 Enregistrer", "de": "💾 Speichern"},
    "saved_ok": {"it": "Salvato!", "en": "Saved!", "es": "¡Guardado!", "fr": "Enregistré !", "de": "Gespeichert!"},
    "load": {"it": "📂 Carica", "en": "📂 Load", "es": "📂 Cargar", "fr": "📂 Charger", "de": "📂 Laden"},
    "delete": {"it": "🗑️ Elimina", "en": "🗑️ Delete", "es": "🗑️ Eliminar", "fr": "🗑️ Supprimer", "de": "🗑️ Löschen"},
    "my_characters": {"it": "📁 I miei Personaggi", "en": "📁 My Characters", "es": "📁 Mis Personajes", "fr": "📁 Mes Personnages", "de": "📁 Meine Charaktere"},
    "my_campaigns": {"it": "📁 Le mie Campagne", "en": "📁 My Campaigns", "es": "📁 Mis Campañas", "fr": "📁 Mes Campagnes", "de": "📁 Meine Kampagnen"},
    "no_saves": {"it": "Nessun salvataggio.", "en": "No saved items.", "es": "Sin guardados.", "fr": "Aucun enregistrement.", "de": "Keine Speicherungen."},
    "level_up": {"it": "⬆️ Sali di Livello", "en": "⬆️ Level Up", "es": "⬆️ Subir de Nivel", "fr": "⬆️ Monter de Niveau", "de": "⬆️ Stufenaufstieg"},
    "new_level": {"it": "Nuovo livello", "en": "New level", "es": "Nuevo nivel", "fr": "Nouveau niveau", "de": "Neue Stufe"},

    # --- Consulta Manuali ---
    "nav_consulta": {"it": "📖 Consulta", "en": "📖 Browse", "es": "📖 Consultar", "fr": "📖 Consulter", "de": "📖 Nachschlagen"},
    "consulta_title": {"it": "📖 Consulta i Manuali", "en": "📖 Browse the Manuals", "es": "📖 Consultar los Manuales", "fr": "📖 Consulter les Manuels", "de": "📖 Handbücher durchblättern"},
    "consulta_desc": {"it": "Sfoglia i PDF dei manuali (SRD e caricati) nella loro forma originale, pagina per pagina.", "en": "Browse your manual PDFs (SRD and uploaded) in their original form, page by page.", "es": "Explora los PDF de tus manuales (SRD y subidos) en su forma original, página por página.", "fr": "Parcourez les PDF de vos manuels (SRD et téléversés) dans leur forme originale, page par page.", "de": "Durchblättere die Handbuch-PDFs (SRD und hochgeladen) in ihrer Originalform, Seite für Seite."},
    "select_manual": {"it": "Manuale", "en": "Manual", "es": "Manual", "fr": "Manuel", "de": "Handbuch"},
    "page_label": {"it": "Pagina", "en": "Page", "es": "Página", "fr": "Page", "de": "Seite"},
    "search_manual": {"it": "Cerca una parola nel manuale", "en": "Search a word in the manual", "es": "Buscar una palabra en el manual", "fr": "Rechercher un mot dans le manuel", "de": "Ein Wort im Handbuch suchen"},
    "search_btn": {"it": "🔍 Cerca", "en": "🔍 Search", "es": "🔍 Buscar", "fr": "🔍 Rechercher", "de": "🔍 Suchen"},
    "go_to_page": {"it": "Vai alla pagina", "en": "Go to page", "es": "Ir a la página", "fr": "Aller à la page", "de": "Zur Seite"},
    "go_btn": {"it": "↪ Vai", "en": "↪ Go", "es": "↪ Ir", "fr": "↪ Aller", "de": "↪ Los"},
    "results_found": {"it": "pagine trovate", "en": "pages found", "es": "páginas encontradas", "fr": "pages trouvées", "de": "Seiten gefunden"},
    "no_results": {"it": "Nessun risultato per questa ricerca.", "en": "No results for this search.", "es": "Sin resultados para esta búsqueda.", "fr": "Aucun résultat pour cette recherche.", "de": "Keine Ergebnisse für diese Suche."},
    "zoom": {"it": "Zoom", "en": "Zoom", "es": "Zoom", "fr": "Zoom", "de": "Zoom"},
    "download_pdf": {"it": "⬇️ Scarica PDF", "en": "⬇️ Download PDF", "es": "⬇️ Descargar PDF", "fr": "⬇️ Télécharger le PDF", "de": "⬇️ PDF herunterladen"},
    "no_manuals_browse": {"it": "Nessun PDF disponibile. Carica un manuale in Libreria (il SRD è già incluso).", "en": "No PDF available. Upload a manual in Library (the SRD is already included).", "es": "No hay PDF disponible. Sube un manual en Biblioteca (el SRD ya está incluido).", "fr": "Aucun PDF disponible. Téléversez un manuel dans la Bibliothèque (le SRD est déjà inclus).", "de": "Kein PDF verfügbar. Lade ein Handbuch in der Bibliothek hoch (das SRD ist bereits enthalten)."},
}


def t(key: str, language: str = "Italiano") -> str:
    """
    Traduce una chiave dell'interfaccia nella lingua data.
    Ripiego: lingua richiesta → inglese → la chiave stessa.
    """
    code = _LANG.get(language, "en")
    entry = TR.get(key)
    if not entry:
        return key
    return entry.get(code) or entry.get("en") or key
