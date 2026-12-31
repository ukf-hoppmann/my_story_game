# Project Backlog Archive

Completed and rejected work items, moved unchanged from `TODO.md` after the
project owner's decision.

Format: Claude_Harness backlog format version 3. The rules are defined in
`docs/techdocs/interfaces.md` of the ToDo Viewer.

## Work items

- `TASK-013` **Interne StableIds nativ als UUID führen**
  - Uid: 06295970-6e95-4236-b98b-93e4a563f27b.
  - Type: Task.
  - Parent: `EPIC-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-11.
  - Area: Domainmodell, Persistenz und API.
  - Priority: Important.
  - Dependencies: `STORY-001`, `STORY-002`.
  - Goal: Alle vom Storygame kontrollierten kanonischen Identitäten als
    streng validierte UUIDs modellieren und in PostgreSQL nativ als UUID
    speichern, während Keycloak-, TOML-, Prompt-, Provider-, Modell- und
    lokale LLM-Referenzen textuell bleiben und menschlich lesbare Namen in
    eigenen Fachfeldern liegen.
  - Completion criteria: `StableId` akzeptiert ausschließlich UUIDs;
    GameRun-, Entity-, Link-, Fact-, Rule-, Goal- und Turn-IDs sowie ihre
    internen Referenzen sind in Domain, API und PostgreSQL UUID-typisiert;
    Goal-Entity-Referenzen liegen nicht mehr als ID-Strings in JSONB;
    GameRun besitzt einen getrennten Anzeigenamen; lokale LLM-Referenzen
    werden weiterhin erst durch die Application auf StableIds abgebildet;
    Fremd- und Konfigurationsreferenzen bleiben Text; die dokumentierte
    Datenstrategie wurde vor der Schemaänderung bestätigt und die
    vollständige isolierte Harness-Verifikation besteht.
  - Resolution: Implemented, verified and confirmed by the owner on
    2026-08-11.

- `TASK-030` **Frontend-Fehler diagnostizierbar machen (Logging + konkrete Fehlermeldungen)**
  - Uid: 09fb6c9d-5507-4782-8a08-8593d8621993.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-09-10.
  - Area: Web-Frontend, Betrieb und Diagnose.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Anlass war ein konkreter Vorfall am 2026-09-10: Im Wizard schlug
    "Geschichte beginnen" nach längerer Bearbeitungszeit auf dem
    Review-Schritt fehl. Die UI zeigte nur die generische Meldung "Die
    Geschichte konnte nicht gestartet werden. Bitte versuche es erneut."
    ([Wizard.tsx:506-509](Frontend-Web/src/routes/Wizard/Wizard.tsx:506));
    die eigentliche Ursache (`POST /api/v1/runs` → `401 Unauthorized`,
    vermutlich abgelaufenes Keycloak-Token, das
    `keycloak.onTokenExpired`/`updateToken` nicht rechtzeitig aufgefrischt
    hat, siehe [auth.ts:22-31](Frontend-Web/src/api/auth.ts:22)) war nur
    über `docker compose logs backend` rekonstruierbar, nicht aus der
    Anwendung selbst. Zusätzlich verschlucken
    `handleCreateProposal`/`handleConfirmAndStart` in
    [Wizard.tsx:151-168](Frontend-Web/src/routes/Wizard/Wizard.tsx:151)
    jeden Fehler, der nicht über den RTK-Query-Mutation-State läuft, in
    einem leeren `catch {}` — ein synchroner Fehler vor dem eigentlichen
    Request bliebe komplett unsichtbar. Analog zu `TASK-024`
    (Backend-Logging) soll das Frontend eigene Fehler und fehlgeschlagene
    API-Aufrufe sichtbar protokollieren (mindestens Browser-Konsole mit
    Statuscode/Fehlercode; zu klären, ob zusätzlich ein Versand ans Backend
    sinnvoll ist) und dem Nutzer bei bekannten Fehlerarten (insbesondere
    `401`/Session abgelaufen) eine konkretere, handlungsleitende Meldung
    statt eines generischen Textes zeigen.
  - Completion criteria: Entschieden und dokumentiert ist, welche
    Frontend-Ereignisse wo geloggt werden (Konsole und/oder Versand ans
    Backend) und wie das mit dem bestehenden `DiagnosticsLog`-Konzept aus
    `TASK-024` zusammenpasst. Kein `catch {}` in `Wizard.tsx`/vergleichbaren
    Flows schluckt einen Fehler mehr stillschweigend. Ein
    abgelaufenes/ungültiges Token bei einem API-Aufruf führt zu einer für
    den Nutzer verständlichen, vom generischen Fehler unterscheidbaren
    Meldung (z. B. "Sitzung abgelaufen, bitte neu anmelden") statt der
    pauschalen "konnte nicht gestartet werden"-Meldung. Tests belegen das
    neue Verhalten. - Umsetzung (2026-09-13): Die Fehlerbehandlung ist in
    drei Kategorien geteilt: `401` löst einen erzwungenen Re-Login aus und
    wird nicht ans Backend geloggt; sonstige Backend-Fehler zeigen den
    echten Backend-Text; sonstige Frontend-Fehler werden fire-and-forget an
    `POST /api/v1/diagnostics/frontend-errors` gemeldet. Backend-seitig
    kamen `FrontendToolingError`, `ReportFrontendError` und der
    Diagnostics-Router hinzu. Frontend-seitig klassifiziert `toQueryError()`
    zentral, und `ErrorBanner` wird von Wizard, Library und Play verwendet.
    Die stillen `catch {}`-Blöcke sind entfernt. 547 Backend-Tests und 128
    Frontend-Tests sowie Typecheck und Lint waren erfolgreich. Eine
    Verifikation mit tatsächlich abgelaufenem Token oder echtem
    Netzwerkfehler steht noch aus.
  - Resolution: Confirmed by the project owner on 2026-09-13.

- `TASK-024` **Logging-Grundlage einführen**
  - Uid: 0a252b06-38d3-4426-b83b-351c1ced6bf9.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Betrieb und Diagnose.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Eine schlanke, projektweite Logging-Grundlage schaffen. Das
    Projekt enthielt zuvor kein einziges Log: weder Modellaufrufe noch
    verworfene Vorschläge, Revisionskonflikte oder Providerfehler
    hinterließen eine Spur. Wiederkehrende Probleme im Spielbetrieb waren
    dadurch nicht erkennbar.
  - Completion criteria: Es ist entschieden, welche Ereignisse geloggt
    werden und auf welcher Stufe, wie die Ausgabe konfiguriert wird und wie
    die Schichtengrenzen eingehalten bleiben — die Domain loggt nicht, die
    Application entscheidet fachlich über einen eigenen
    `DiagnosticsLog`-Port (`record()`/`trace()`), Infrastruktur
    (`structlog`) und Composition Root richten ein. Explizit vom
    Projektbesitzer nachträglich erweitert (2026-08-18): im PROD-Profil
    (Default) dürfen Spielerprosa, Prompts und Rohantworten nicht
    ungefiltert im Log landen — durchgesetzt über das geschlossene,
    typisierte `DiagnosticEvent`-Schema, nicht nur per Konvention; im
    ausdrücklich aktivierten DEBUG-Profil wird dagegen bewusst exzessiv
    geloggt, inklusive roher Prompts/Provider-Antworten (in den
    LM-Studio-Adaptern) und transformierter Zwischendaten an jeder
    Operationsgrenze (`trace()` in Application), damit auch Fehler innerhalb
    einer Transformation auffindbar sind. Mindestens fehlgeschlagene
    Modellaufrufe, verworfene Änderungsvorschläge und Revisionskonflikte
    sind über `record()` sichtbar. Bestehende typisierte Fehler bleiben
    unverändert; das Log ergänzt sie, ersetzt sie nicht. Der Modus ist
    zentral in der versionierten `configs/app.toml` (`[logging]`) gepflegt —
    dort steht aktuell `mode = "debug"`, weil der Projektbesitzer derzeit
    durchgängig mit Debug arbeitet;
    `STORY_GAME_LOG_MODE`/`STORY_GAME_LOG_LEVEL` bleiben als
    Laufzeit-Override erhalten (Env-Var schlägt Datei schlägt
    Hardcoded-Default), geladen über
    `TomlAppConfigurationLoader`/`LoggingSettings.resolve()`. Geloggt wird
    gleichzeitig nach stdout und in eine rotierende Datei
    (`logs/story-game.log`, Default 10 MiB × 5 Backups, Pfad und Rotation in
    derselben Config-Datei einstellbar); `logs/` ist per `.gitignore`
    ausgeschlossen und in `compose.yaml` als Volume gemountet, damit die
    Datei Container-Neustarts übersteht. `PlayStoryTurn`,
    `InitializeGameRun` und die Story-Workflow-Operationen sind in der
    FastAPI-App verdrahtet; die Diagnostics-Verdrahtung lebt im Composition
    Root und im Human-Inspection-Testbündel
    (`tests/infrastructure/llm/lmstudio/human_test_support.py`, dort bewusst
    fest auf Debug verdrahtet).
  - Resolution: Confirmed by the project owner on 2026-08-19.

- `STORY-002` **Datenbankanbindung für den Storygame-Zustand**
  - Uid: 16d998a7-969b-4ce8-99ca-a7baece91c82.
  - Type: Story.
  - Parent: `EPIC-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Persistenz.
  - Priority: Important.
  - Dependencies: `STORY-001`.
  - Goal: GameRun und revisionierten GameState über einen PostgreSQL-Adapter
    dauerhaft speichern, ohne die Domain an PostgreSQL zu koppeln.
  - Completion criteria: Ein vollständiger neuer Lauf sowie aktuelle und
    historische Revisionen können gespeichert und geladen werden.
    GameConfiguration, WorldState einschließlich Goals und StoryState werden
    rekonstruiert. Konfigurationsrevisionen benötigen keinen Turn; ein
    abgeschlossener Turn und seine Ergebnisrevision werden atomar
    gespeichert. Das alte JSON- und Story-Tabellenmodell ist entfernt;
    PostgreSQL-Integrationstests bestehen.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `STORY-005` **LLM anbinden**
  - Uid: 1827cdc2-1beb-4961-85ad-86ac7310a313.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-07.
  - Area: LLM-Integration.
  - Priority: Important.
  - Dependencies: `STORY-001`, `STORY-002`, `STORY-004`.
  - Goal: Die vereinbarten Modellverträge mit dateibasierten Modell- und
    Promptkatalogen sowie einem austauschbaren Provider-Adapter und
    Provider-Client ausführbar verbinden.
  - Completion criteria: TOML-basierte globale Konfiguration und
    versionierte Promptdateien werden über Application-Ports geladen.
    Provider-Geheimnisse kommen aus einer zugelassenen externen
    Laufzeitquelle. Ein tatsächlicher Modellaufruf kann über einen
    Testdouble und den vorgesehenen Providerpfad ausgeführt werden;
    Rohantworten und Providerfehler bleiben transient beziehungsweise werden
    in die Application-eigene Fehlerfamilie übersetzt.
  - Resolution: Confirmed by the project owner on 2026-08-19.

- `STORY-003` **API für den Storygame-Zustand**
  - Uid: 1a0ca277-00fd-4f78-ba64-4a6ef965d5dc.
  - Type: Story.
  - Parent: `EPIC-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: API.
  - Priority: Important.
  - Dependencies: `STORY-002`.
  - Goal: Den Storygame-Zustand über eine stabile API für die späteren
    Benutzeroberflächen und Anwendungsfälle zugänglich machen. Die API
    trennt Lesen, fachliche Änderungsanträge und deren geprüfte Übernahme.
  - Completion criteria: Ein Client kann einen Storygame-Zustand anlegen,
    laden und fachlich valide Änderungen anfordern. Die API gibt keine
    direkten LLM-Schreibrechte frei, validiert Referenzen und
    Zustandsrevisionen und liefert verständliche Fehler bei ungültigen oder
    veralteten Änderungen. API- und Integrations-Tests prüfen die
    unterstützten Abläufe. Erfüllt über `TASK-029`
    (Lauf-Lebenszyklus-Endpunkte: Liste, Laden, Vorlage anlegen, Abzweig,
    Zug) und den Propose/Confirm-Init-Flow (`POST /api/v1/runs/proposals`,
    `POST /api/v1/runs`); Fehlerabbildung in
    `Backend/src/story_game/api/errors.py` deckt Revisionskonflikte,
    ungültige Referenzen, Domain-Ablehnung und Statusverletzungen typisiert
    ab; `Backend/tests/api/test_api.py` (12 Tests) prüft Laden, Liste,
    Propose/Confirm, Playthrough-Start und Turn-Play inklusive
    Ablehnungsfällen.
  - Resolution: Confirmed by the project owner on 2026-08-19.

- `TASK-006` **Komponierbare Operationsarchitektur verbindlich einführen**
  - Uid: 214cce18-a26f-4cd4-99ff-8e14991b99c2.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-08-05.
  - Area: Anwendungsarchitektur.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die bestehende GameState-Anwendung verhaltensgleich auf kleine
    typisierte Operationen, anwendungseigene Ports und explizite Verdrahtung
    migrieren und diese Struktur anschließend als verbindlichen
    Architekturvertrag festhalten.
  - Completion criteria: Die frühere GameState-Service-Fassade enthält keine
    Anwendungslogik mehr; Erstellen, Laden und Committen sind unabhängig
    testbare Operationen mit `Success`- und `Failure`-Ergebnissen; Domain
    und Anwendung hängen nicht von API oder Infrastruktur ab;
    Architekturtests sichern die Grenzen; eine verständliche deutsche
    Erklärung und die verbindliche Regelquelle sind vorhanden; die
    vollständige isolierte Prüfung mit PostgreSQL besteht.
  - Resolution: Confirmed by the project owner on 2026-08-05.

- `TASK-020` **Extraktionsvertrag und Modellaufruf für einen Zug**
  - Uid: 25ddeb7f-3ced-414b-a847-bc89e9da2b05.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: LLM-Integration und Story-Workflow.
  - Priority: Important.
  - Dependencies: `TASK-017`, `TASK-019`.
  - Goal: Aus der neu erzeugten Prosa und dem relevanten bestehenden
    Weltausschnitt strukturierte, noch nicht freigegebene
    Änderungskandidaten gewinnen. Ein kombinierter Aufruf, weil lokale
    Modellaufrufe lange dauern; eine spätere Aufteilung in gezielte
    Teilaufrufe bleibt möglich.
  - Completion criteria: Ein eigener Extraktionsport mit typisiertem Request
    und Kandidatentyp existiert; der Kandidat trägt ausschließlich Handles
    und lokale Referenzen, nie stabile IDs oder freigegebene Operationen.
    Eine eigene Extraktionsprojektion nennt bestehende Entitäten über kurze
    Handles, getrennt von der Story-Projektion, die bewusst keine
    Identifikatoren enthält. Der Adapter übermittelt ein geschlossenes
    JSON-Schema und lehnt unbekannte Felder, falsche Typen, leere und
    abgeschnittene Antworten ab; Rohantworten überschreiten die Portgrenze
    nicht. Der Modellrequest enthält Systemprompts, die neue Prosa und den
    Vergleichsausschnitt, aber keine Spielereingabe und kein Storyprofil.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `STORY-006` **Story Generation erstellen**
  - Uid: 2ddc3279-0622-48fb-b2e7-81153aab27d0.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-07.
  - Area: Story-Workflow.
  - Priority: Important.
  - Dependencies: `STORY-005`, `STORY-010`.
  - Goal: Aus GameConfiguration, relevantem WorldState, StoryState und
    aktuellem Spielerprompt eine fachlich definierte
    Story-Generation-Anfrage zusammensetzen und daraus normalisierte
    Story-Prosa erzeugen.
  - Completion criteria: Der Workflow wählt und strukturiert den Kontext in
    der Application, ruft den Story-Port auf und liefert bei Erfolg
    nichtleere, valide Prosa. Adapter wählen keine Spieldaten aus und
    verändern keinen kanonischen GameState. Provider-, Timeout-, Leer- und
    Fehlerszenarien sind über beobachtbares Workflowverhalten getestet.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-011` **Zweistufige Initialisierung orchestrieren**
  - Uid: 31025c0c-1cba-4ab6-8435-c3c6537c11fe.
  - Type: Task.
  - Parent: `STORY-009`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: Application-Orchestrierung.
  - Priority: Important.
  - Dependencies: `TASK-007`, `TASK-010`.
  - Goal: StoryState-Erzeugung und initiale WorldState-Extraction als
    getrennte Operationen unter einem transienten Gesamtworkflow ausführen.
  - Completion criteria: Extraction startet ausschließlich nach
    erfolgreicher Story-Erzeugung; Initialprompt wird nur dem Story-Aufruf
    übergeben; Fehler identifizieren ihre Stage und stoppen den Ablauf;
    Erfolg liefert genau einen StoryState und WorldState; kein Repository,
    GameRun oder GameState wird geschrieben.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-032` **Zusammenfassung als Kette statt rollierendem Ersatz**
  - Uid: 43bbdc90-5502-445d-840e-10be91500db2.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-09-14.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: `TASK-023`.
  - Goal: Die in `TASK-023` eingeführte "rollierende Zusammenfassung"
    ersetzt nach jedem Zug die bisherige Zusammenfassung vollständig durch
    eine neu erzeugte (siehe `StoryState`, das nur die *eine aktuelle*
    Zusammenfassung hält, und die in `b4ff9d4` neu verdrahtete
    Chronik-Anzeige in [Play.tsx](Frontend-Web/src/routes/Play/Play.tsx),
    die genau dieses eine `story.summary` zeigt). Das soll sich ändern:
    Statt die eine bestehende Zusammenfassung durch eine neu geschriebene zu
    überschreiben, soll je Zug (oder Zug-Batch) ein neuer, eigenständiger
    Zusammenfassungs-Abschnitt entstehen, der zu den bisherigen Abschnitten
    hinzukommt, statt sie zu ersetzen. Aneinandergereiht ergeben diese
    Abschnitte der Reihe nach die bisher gespielte Geschichte — explizit
    **keine** vom Modell laufend umgeschriebene Gesamtzusammenfassung,
    sondern eine fortlaufende Kette bereits fertiger, unveränderter
    Abschnitte.
  - Completion criteria: `StoryState` (oder ein neues Modell) hält eine
    geordnete Folge von Zusammenfassungs-Abschnitten statt einer einzelnen
    Zusammenfassung; ein abgeschlossener Zug hängt genau einen neuen
    Abschnitt an, bestehende Abschnitte werden nicht verändert. Entschieden
    und dokumentiert ist die Granularität (ein Abschnitt pro Zug oder pro
    Zug-Batch/Kapitel) und wie mit potenziell vielen Abschnitten über eine
    lange Spielzeit umgegangen wird (z. B. Anzeige/Prompt-Kontext-Budget),
    ohne dass das die Kettenstruktur selbst aufgibt. Die Chronik-Ansicht im
    Frontend zeigt die Abschnitte in Reihenfolge (Ersatz für die bisherige
    Einzeltext-Anzeige aus `b4ff9d4`). Tests belegen, dass ein neuer Zug
    bestehende Abschnitte unverändert lässt und dass die Abschnittsfolge in
    Erzeugungsreihenfolge sortiert bleibt. - Umsetzung (2026-09-15):
    `StorySummary` wurde zu `StorySummarySegment` mit
    `from_sequence`/`through_sequence`
    ([story.py](Backend/src/story_game/domain/story.py));
    `StoryState.summaries: tuple[StorySummarySegment, ...]` ersetzt das
    Einzelfeld, `add_turn()` hängt an statt zu ersetzen, neue Invariante
    erzwingt eine lückenlose Abschnittsfolge. Zwei bewusst getrennte, über
    `configs/app.toml` (`[story_summary]`) konfigurierbare Werte: `interval`
    (Default 4) — alle wie viele Züge ein neuer Abschnitt entsteht; das
    seltene, gebatchte `SummarizeStory`, aufgerufen nur an der
    Intervallgrenze, bekommt ausschließlich die eigenen Fenster-Züge (nicht
    mehr die alte Zusammenfassung — `previous_summary` entfällt komplett),
    so bleibt der Aufruf unabhängig von der Spieldauer.
    `context_segment_count` (Default 3,
    `SelectionBudget.summary_segment_count`) bestimmt, wie viele der
    jüngsten Abschnitte der günstige Pro-Zug-Erzählkontext bekommt; die
    unabhängige `recent_turn_count=2` blieb unverändert. Persistenz: neue
    Tabelle `story_summary_segments` (Migration
    `005_story_summary_segments.sql`), reines Append, alte
    `summary_*`-Spalten auf `story_state_metadata` entfernt. API/Frontend:
    `summary` → `summaries`-Liste durchgängig bis zur Chronik-Ansicht in
    [Play.tsx](Frontend-Web/src/routes/Play/Play.tsx), die jetzt alle
    Abschnitte rendert. Die aktuellen Repository-Werte überschreiben die
    Defaults: `interval = 1` und `context_segment_count = 2` in
    `Backend/configs/app.toml`. 552 Backend-Tests grün (`cd Backend &&
    pytest`; ein unabhängiger Fehlschlag in `test_llm.py` wegen einer
    bestehenden `configs/llm.toml`-Abweichung bleibt offen), 129
    Frontend-Tests grün, Typecheck und Lint fehlerfrei. Nicht live gegen LM
    Studio/Postgres verifiziert.
  - Resolution: Confirmed by the project owner on 2026-09-21.

- `STORY-004` **Anbindungsverträge definieren**
  - Uid: 4c7ee7b8-e9eb-4bd6-bc3b-117df0da8a24.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-06.
  - Area: LLM-Integration.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die providerunabhängigen, typisierten Verträge für
    Story-Erzeugung, Extraktion und Modellaufrufe als Application-eigene
    Ports festlegen.
  - Completion criteria: Task-spezifische Requests und Success-Daten, eine
    geeignete typisierte Generation-Call-Hülle sowie die gemeinsame
    `Success`-/`Failure`- und `LLMError`-Grenze sind dokumentiert,
    implementiert und unabhängig testbar. Providerobjekte, Rohantworten und
    konkrete Providerformate überschreiten die Application-Grenze nicht.
  - Resolution: Confirmed by the project owner on 2026-08-19.

- `TASK-007` **Spielercharakter und Control-Policy in STORY-008 ergänzen**
  - Uid: 4dc7904a-fcf7-4d89-89ee-8a14d21c91bc.
  - Type: Task.
  - Parent: `STORY-008`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: Story-Initialisierung und Promptprojektion.
  - Priority: Important.
  - Dependencies: `STORY-005`.
  - Goal: Den bestehenden Story-Init um einen User-definierten
    PlayerCharacterSeed, gültige Perspective-/Control-Kombinationen und die
    klare Director-Semantik erweitern.
  - Completion criteria: Player-Aufrufe enthalten genau einen
    vertrauenswürdigen Charakter; Director-Aufrufe enthalten weder Charakter
    noch Player-Agency-Anweisung; First und Second Person mit Director sowie
    fehlende oder unerwartete Seeds werden vor jedem Modellaufruf
    abgewiesen; Prompt-, Application-, Adapter- und Live-Test-Inputs sind
    angepasst.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-004` **Vorschlags- und Freigabegrenze für Zustandsänderungen definieren**
  - Uid: 50a1ebbb-b14b-4a9a-8129-9821e69e094d.
  - Type: Task.
  - Parent: `STORY-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: `TASK-002`, `TASK-003`.
  - Goal: Unbestätigte LLM-Vorschläge als transiente Application-Daten von
    freigegebenen Domain-Operationen und dem kanonischen GameState trennen.
  - Completion criteria: `ProposedChangeSet` liegt ausschließlich in der
    Application und wird nicht persistiert. Rohdaten oder Prosa können den
    GameState nicht direkt verändern. Nur ein `ApprovedChangeSet` kann auf
    der erwarteten Revision angewendet werden; veraltete Revisionen und
    ungültige Referenzen werden abgewiesen.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-016` **Mehrere gesteuerte Figuren im Director Mode**
  - Uid: 538c6ab4-a96f-48d9-8cbc-2baeed11e243.
  - Type: Task.
  - Parent: `EPIC-001`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Domainmodell, Story-Initialisierung und API.
  - Priority: Important.
  - Dependencies: `TASK-007`, `TASK-010`, `TASK-011`.
  - Goal: Klären und umsetzen, wie ein Benutzer im Director Mode eine oder
    mehrere Figuren steuert. Heute bindet `GameRunMember` genau eine Figur,
    und die Director-Initialisierung lässt die Bindung bewusst leer.
  - Completion criteria: Entschieden und dokumentiert ist, ob eine
    Mitgliedschaft mehrere gesteuerte Figuren binden darf und wie diese bei
    der Welt-Erzeugung entstehen; Domain, Persistenz und API bilden das
    Ergebnis ab; die Kontextauswahl nimmt alle gesteuerten Figuren auf.
  - Resolution: Confirmed by the project owner on 2026-08-19. Umgesetzt am
    2026-08-18. `GameRunMember.player_entity_id` (ein optionaler Wert) wurde
    zu `controlled_entity_ids: tuple[StableId, ...]` generalisiert;
    `PlayerCharacterSeed` wurde zu `ControllableCharacterSeed` und der
    Request nimmt eine Liste `controllable_characters` statt eines
    Einzelwerts. Player Mode verlangt weiterhin genau eine Figur; Director
    Mode erlaubt 0..N explizit benannte Figuren (neuer Policy-Fehler
    `duplicate_controllable_character` bei doppelten Namen). Die reservierte
    Referenz bei der Welt-Extraktion wurde von einem festen
    `player_character`-Wort auf eine Liste (`player_character`,
    `player_character_2`, …) erweitert. Betroffen: Domain (`game_run.py`,
    `game_state.py`), Application (`initialization_policy.py`,
    `initial_world_extraction.py`, `play_story_turn.py`,
    `story_turn_context.py`, `select_always_included.py`,
    `story_turn_context_models.py`), LM-Studio-Adapter, API
    (`schemas/common.py`, `schemas/runs.py`, `routers/runs.py`,
    `mappers/state.py`), Postgres-Migration
    `003_controllable_characters.sql` (neue Tabelle
    `game_run_member_controlled_entities` statt der Spalte
    `player_entity_id`). Zusätzlich wurde `generate_story.py`s System-Prompt
    um eine feste NPC-Agency-Anweisung ergänzt (nur gesteuerte Figuren
    handeln auf Prompt-Basis) — best effort, ohne Durchsetzung.

- `TASK-017` **Story-Generation-Aufruf für einen regulären Storyzug**
  - Uid: 549db5f6-22ad-49a6-b482-97963d0b5a83.
  - Type: Task.
  - Parent: `STORY-006`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: `STORY-005`, `TASK-015`.
  - Goal: Den ausgewählten Turn-Kontext in den bestehenden
    `StoryGenerationRequest` projizieren, den Story-Port aufrufen und daraus
    normalisierte Prosa für den nächsten Zug erhalten. Zusammen mit
    `TASK-015` erfüllt dieser Task die Completion criteria von `STORY-006`.
  - Completion criteria: Eine Application-Operation bildet den Kontext auf
    die fünf Textfelder des Requests ab, löst Promptprofil und aktives
    Story-Modell auf und ruft den Story-Port auf; Erfolg liefert nichtleere
    normalisierte Prosa; Provider-, Timeout-, Leer- und Fehlerszenarien
    führen zu typisierten, sichtbaren Failures ohne Retry; der Adapter wählt
    keine Spieldaten aus; kein kanonischer GameState wird gelesen oder
    geschrieben; ein leerer Weltausschnitt erzeugt einen gültigen Request
    statt eines Abbruchs. Verdecktes Wissen wird in diesem ersten Wurf
    bewusst nicht gekennzeichnet; diese Entscheidung wird unter `TASK-018`
    beobachtet und gegebenenfalls nachgezogen.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-029` **Lauf-Lebenszyklus-Endpunkte mit fester Entwicklungsidentität**
  - Uid: 55f71edd-dde1-4663-9e91-fb4c97e8e28d.
  - Type: Task.
  - Parent: `STORY-003`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-18.
  - Area: API.
  - Priority: Important.
  - Dependencies: `STORY-008`, `STORY-009`, `STORY-010`, `TASK-022`.
  - Goal: Die vorhandenen `InitializeGameRun`- und `PlayStoryTurn`-Workflows
    über echte HTTP-Endpunkte erreichbar machen, damit eine UI eine
    Geschichte auflisten, laden, starten und einen Zug spielen kann — ohne
    Keycloak, über eine fest verdrahtete, austauschbare
    Entwicklungsidentität. Ergänzt eine neue `StartPlaythrough`-Operation:
    `InitializeGameRun` legt eine unveränderliche `DRAFT`-Vorlage an; erst
    ein expliziter Abzweig kopiert sie in einen unabhängigen `ACTIVE`-Lauf,
    sodass dasselbe Szenario mehrfach gespielt werden kann.
  - Completion criteria: `GET /api/v1/runs` (Liste), `GET
    /api/v1/runs/{run_id}` (laden), `POST /api/v1/runs` (Vorlage erzeugen),
    `POST /api/v1/runs/{run_id}/playthroughs` (Abzweig) und `POST
    /api/v1/runs/{run_id}/turns` (Zug) sind implementiert; die alten
    provisorischen Endpunkte (`POST /api/v1/runs` mit rohem GameDocument,
    `GET .../state`) sind ersetzt. Ein Zug gegen eine `DRAFT`-Vorlage wird
    mit `run_not_active` abgewiesen; ein Abzweig von einem bereits aktiven
    Lauf mit `playthrough_source_not_draft`. Eine feste, über
    `STORY_GAME_DEV_ISSUER`/`STORY_GAME_DEV_SUBJECT` konfigurierbare
    Identität wird über eine einzige austauschbare Dependency aufgelöst.
    `StoryInitializationError`, `StoryTurnError` und `ContextSelectionError`
    sind vollständig auf HTTP-Fehlercodes abgebildet. Ein neuer
    `PlayableRunLister`-Port mit PostgreSQL-Adapter und zusätzlichem
    `(issuer, subject)`-Index liefert die Liste ohne vollen WorldState pro
    Zeile. Alle betroffenen Tests (`tests/api`) sind angepasst und bestehen;
    der volle End-to-End-Ablauf (Vorlage → Abzweig → Zug) wurde manuell
    gegen echtes PostgreSQL und LM Studio geprüft. Ein öffentlicher
    Konfigurations- oder Auth-Endpunkt ist weiterhin nicht Teil dieser
    Arbeit.
  - Resolution: Confirmed by the project owner on 2026-08-19. Subsequent
    state: The completed item records the then-current fixed development
    identity and direct initialization flow. Since 2026-09-08, run endpoints
    authenticate Keycloak bearer tokens and authorize access by membership.
    Since 2026-09-09, the public prompt-profile catalog plus proposal-time
    and revisioned configuration selection extend the API. The current
    public contract is maintained in `docs/human/technical/api.md`; this
    historical completion record remains unchanged.

- `STORY-010` **Initialen GameRun atomar anlegen**
  - Uid: 56696044-169d-4482-ae1f-4f11f190c283.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: Story-Initialisierung und Persistenz.
  - Priority: Important.
  - Dependencies: `STORY-002`, `STORY-008`, `STORY-009`.
  - Goal: Den erfolgreich erzeugten transienten StoryState und WorldState zu
    einem vollständigen initialen GameState zusammenführen und zusammen mit
    dem GameRun als Revision 1 atomar anlegen.
  - Completion criteria: Ein sichtbarer Application-Workflow orchestriert
    Story- und WorldState-Initialisierung; Modell- oder Validierungsfehler
    hinterlassen keinen GameRun; Erfolg persistiert genau einen
    vollständigen GameRun mit Revision 1; Wiederholungs- und
    Konfliktverhalten sind getestet. Ein öffentlicher HTTP-Startendpunkt
    bleibt Teil von `STORY-003`.
  - Resolution: Implemented and verified on 2026-08-11. `InitializeGameRun`
    creates a `DRAFT` run, revision 1, the initiator's `OWNER` membership,
    and the UUID-backed Player Mode binding; persistence conflicts and
    all-or-nothing failure paths are covered. No public HTTP endpoint was
    added.

- `TASK-027` **Belege der Änderungsvorschläge optional anfordern**
  - Uid: 57815463-85d2-49ee-8ad5-4f3860db5e34.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: LLM-Integration und Diagnose.
  - Priority: Important.
  - Dependencies: `TASK-021`.
  - Goal: Das Modell je vorgeschlagener Änderung ein wörtliches Zitat aus
    der Erzählung mitliefern lassen, als Grundlage für den automatischen
    Review und für eine spätere Anzeige. Weil Ausgabetoken lokal die
    langsamste und bei API-Abrechnung die teuerste Ressource sind, muss die
    Anforderung abschaltbar sein.
  - Completion criteria: Der Extraktions-Request trägt einen Schalter; der
    Adapter wählt danach zwischen zwei Schemavarianten, sodass ohne Schalter
    kein Belegfeld im Schema erscheint. Belege erreichen als Zitat die
    `ProposalEvidence` der jeweiligen Änderung. Der transiente Vorschlag ist
    im Zugergebnis lesbar, damit die Begründungen überhaupt sichtbar werden
    können; persistiert wird er nicht. Eine fehlende Begründung verwirft
    einen Vorschlag nicht. Die Initial-Extraction bleibt unberührt.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-033` **Vorgeschlagene Fortsetzungsoptionen je Zug erzeugen (Backend/API)**
  - Uid: 66f0c83d-9d8b-4e01-839d-097f0ed1c77d.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-09-15.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Sowohl `GenerateStory`/`StoryGenerationData` (reguläre Züge,
    [generate_story.py](Backend/src/story_game/application/generate_story.py))
    als auch `GenerateInitialStoryState`/`InitialStoryText`
    (Story-Initialisierung/Eröffnung,
    [story_initialization.py](Backend/src/story_game/application/story_initialization.py))
    werden um ein neues strukturiertes Feld für 3-4 kurze, unterschiedliche
    Fortsetzungsvorschläge erweitert — ein Feld je bestehendem LLM-Call,
    kein zusätzlicher Aufruf. Die Optionen werden immer geliefert (keine
    Optional-Logik; die UI entscheidet über die Anzeige), sind transient
    (analog `ProposedChangeSet`, nicht in `StoryTurn`/`GameState`/DB
    persistiert — nur der letztlich gewählte/eingegebene Text landet wie
    bisher als `player_input`) und erscheinen bereits ab dem allerersten
    Zug, also inklusive der Eröffnung vor dem ersten regulären
    `PlayStoryTurn`. Aktuell liefern beide Contracts
    ([llm/contracts.py](Backend/src/story_game/application/llm/contracts.py),
    `StoryGenerationData` nur `text`, `InitialStoryText` nur `text`) reinen
    Fließtext ohne Schema, anders als die Extraktion.
  - Completion criteria: `StoryGenerationRequest`/`-Data` und
    `StoryInitializationRequest`/`InitialStoryText`
    ([llm/contracts.py](Backend/src/story_game/application/llm/contracts.py))
    tragen je ein neues `continuation_options: tuple[str, ...]`-Feld. Die
    Prompt-Tasks `story_generation` und `story_initialization`
    ([story.base/1.toml](Backend/prompts/story.base/1.toml)) weisen das
    Modell entsprechend an. Alle drei Provider-Wires (LM
    Studio/`openai_compatible`, Gemini, Groq — siehe
    [story_generation_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/story_generation_wire.py))
    liefern das Feld strukturiert per JSON-Schema statt es aus Fließtext zu
    parsen, analog
    `turn_extraction_wire.py`/`json_schema.py::strict_json_schema()`.
    `PlayedStoryTurn`
    ([play_story_turn.py](Backend/src/story_game/application/play_story_turn.py))
    und das Ergebnis von `InitializeStory`/`ProposeGameRun` tragen die
    Optionen transient weiter; die API-Antwortschemas (`TurnResult` für
    reguläre Züge, `RunProposalModel` für die Eröffnung,
    [schemas/runs.py](Backend/src/story_game/api/schemas/runs.py))
    exponieren sie, ohne sie in persistierten Modellen (`StoryTurnModel`,
    `GameState`) zu führen. Die notwendige Amendment von
    `.harness/architecture/llm-integration.md` §5 ("A successful
    Story-generation result MUST contain normalized story prose.") ist vom
    Projekt-Owner freigegeben, bevor der neue, transiente, nicht-kanonische
    Optionsvertrag umgesetzt wird. Tests belegen Schema, Wire-Mapping (Mock)
    und Prompt-Vertrag für beide Call-Typen (Initialisierung und regulärer
    Zug). - Umsetzung (2026-09-17): `§5`/`§5a` von `llm-integration.md` um
    den transienten Optionssatz ergänzt.
    `StoryGenerationData`/`InitialStoryText` tragen `continuation_options:
    tuple[str, ...]` (mindestens ein Eintrag, sonst `ValueError`). Für die
    Eröffnung ein neues transientes Trägerobjekt `GeneratedStoryOpening` (in
    [story_initialization.py](Backend/src/story_game/application/story_initialization.py),
    `story_state` + `continuation_options`), da `StoryState` selbst frei von
    nicht-kanonischen Daten bleiben muss; von dort durchgereicht über
    `InitializedStory` → `GameRunProposal` (nicht in
    `CachedGameRunProposal`, das nur bis zum Bestätigen lebt und die
    Optionen nie wieder braucht). Für reguläre Züge genügt ein einzelnes
    neues Feld auf dem bereits transienten `PlayedStoryTurn`. Beide
    LLM-Wires
    ([story_generation_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/story_generation_wire.py),
    [story_initialization_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/story_initialization_wire.py))
    nutzen jetzt striktes JSON-Schema-Output statt Fließtext, über ein
    gemeinsames `WireNarrationWithOptions`-Modell (neu:
    [narration_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/narration_wire.py))
    statt zweier identischer Klassen; das Schema wird einmalig pro Modul
    gebaut, nicht pro Aufruf. API-seitig bündelt ein neues gemeinsames
    `ContinuationModel` (`narration` + `options`) Prosa und Optionen
    explizit an einer Stelle in `TurnResultModel` und `RunProposalModel`
    ([schemas/runs.py](Backend/src/story_game/api/schemas/runs.py)) —
    `RunProposalModel.opening_narration` entfällt dafür bewusst (Breaking
    Change; das bestehende Wizard-Frontend, das dieses Feld noch liest,
    braucht einen eigenen Folge-Task, siehe unten).
    `docs/human/technical/api.md` auf das neue Antwortformat aktualisiert.
    575 Backend-Tests grün (`cd Backend && pytest`; derselbe einzelne,
    unabhängige `test_llm.py`-Fehlschlag wie bei TASK-032 bleibt offen),
    inklusive neuer Wire-Level-Tests (`test_story_generation_wire.py`,
    `test_story_initialization_wire.py`) und aktualisierter
    Application-/Adapter-/API-Tests. Nicht live gegen LM Studio/Gemini/Groq
    verifiziert (nur automatisierte Tests mit Mocks/Doubles) — insbesondere
    nicht geprüft, ob jeder Provider striktes `response_format.json_schema`
    tatsächlich zuverlässig einhält. Offen/zu entscheiden:
    `continuation_options` ist aktuell hart nicht-leer validiert (passend zu
    "immer liefern"), was strenger ist als die Architektur-Formulierung "MAY
    also contain" — falls ein Modell legitim eine Erzählung ohne sinnvolle
    Fortsetzungsoptionen liefert (z. B. ein Enden-Beat), schlägt aktuell der
    ganze Aufruf fehl statt nur die Optionen leer zu lassen.
  - Resolution: Confirmed by the project owner on 2026-09-21.

- `STORY-009` **Initialen WorldState extrahieren**
  - Uid: 683fa34f-22ff-44f5-8a30-3662c8591165.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: WorldState-Initialisierung.
  - Priority: Important.
  - Dependencies: `STORY-005`, `STORY-008`.
  - Goal: Aus der Eröffnungsprosa, den erforderlichen Modusdaten und dem im
    Player Mode vorhandenen vertrauenswürdigen Spielercharakter einen
    transienten, fachlich validierten WorldState bilden, ohne einen GameRun
    oder GameState teilweise zu persistieren.
  - Completion criteria: Ein eigener Initial-Extraction-Port erhält weder
    ursprünglichen Initialprompt noch Storyprofil oder vorhandenen
    WorldState; sein strukturiertes Schema enthält nur Entitäten,
    Beziehungen und Fakten mit lokalen Referenzen; das Modell erzeugt keine
    Spielerfigur, StableIds, Sichtbarkeit, Evidenz, KnowledgeEntries,
    WorldRules oder Goals; die Application erzeugt im Player Mode die
    Spielerfigur sowie in allen Modi StableIds und neutrale weitere
    Charaktere, validiert alle Referenzen und Domain-Invarianten und
    übernimmt nur einen vollständigen WorldState; Provider-, Schema-,
    Referenz- oder Domainfehler erzeugen keinen Teilzustand und keinen
    Retry. Eine übergeordnete Operation liefert StoryState und WorldState
    gemeinsam, persistiert aber nichts; der Live-Test gibt beide Requests
    und Ergebnisse aus.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-022` **Vollständigen Storyzug orchestrieren**
  - Uid: 7296ef38-8602-4291-8796-c52eb1ccf357.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Application-Orchestrierung.
  - Priority: Important.
  - Dependencies: `TASK-021`.
  - Goal: Laden, Kontextauswahl, Story-Erzeugung, Extraktion, Freigabe und
    atomaren Commit als einen sichtbaren Workflow verbinden.
  - Completion criteria: Die Reihenfolge ist auf Workflowebene sichtbar und
    über beobachtbares Verhalten getestet; die gesteuerte Figur wird aus der
    Mitgliedschaft aufgelöst; Modellaufrufe liegen außerhalb der
    Datenbanktransaktion; ein Fehler vor dem Commit lässt GameState und
    StoryTurn unverändert; Erfolg persistiert StoryTurn und resultierende
    Revision gemeinsam. Ein ausdrücklich aktivierter Live-Test führt einen
    vollständigen Zug gegen LM Studio aus — erfüllt durch
    `TestStoryTurnHuman.test_full_turn`, das `PlayStoryTurn` gegen echtes LM
    Studio und einen In-Memory-Store laufen lässt. Die zuvor offene Lücke,
    dass kein Lauf echtes LM Studio und echte PostgreSQL-Persistenz
    verbindet, ist geschlossen durch
    `TestFullPlaythroughHuman.test_init_and_play_one_turn`
    (`InitializeGameRun` gefolgt von `PlayStoryTurn`, beide gegen echtes LM
    Studio und eine echte PostgreSQL-Instanz, mit Aufräumen des angelegten
    Runs danach; verifiziert am 2026-08-17).
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-019` **Zustandsoperationen für einen Zug ergänzen**
  - Uid: 7b492bad-50e8-46dc-8e84-4e687e164121.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: `TASK-014`.
  - Goal: Die beiden Zustandsoperationen ergänzen, ohne die ein regulärer
    Zug den Weltzustand nicht sinnvoll fortschreiben kann: den Szenenzeiger
    weiterbewegen und eine nicht mehr geltende Tatsache entfernen.
  - Completion criteria: `SetSceneLocations` setzt geordnete Schauplätze und
    weist unbekannte Entitäten sowie Nicht-Orte ab; eine leere Liste löscht
    die Szene. `RemoveFact` entfernt genau eine Tatsache und nimmt das
    Wissen darüber mit, sodass kein verwaistes Wissen zurückbleibt; eine
    unbekannte Tatsache wird abgewiesen. Beide Operationen laufen über den
    freigegebenen Änderungssatz und erhöhen die Revision wie jede andere
    Änderung. Die Persistenz benötigt keine Schemaänderung, weil je Revision
    der vollständige Weltsnapshot geschrieben wird.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-008` **Kanonische Evidenz entfernen**
  - Uid: 7edd784d-78d2-4e2d-b81f-0ce0fd823776.
  - Type: Task.
  - Parent: `STORY-009`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: Domainmodell, API und Persistenz.
  - Priority: Important.
  - Dependencies: `STORY-001`, `STORY-002`.
  - Goal: Evidenz aus kanonischen Facts und WorldRules sowie ihren API- und
    PostgreSQL-Repräsentationen entfernen und ausschließlich als transiente
    Application-Reviewinformation beibehalten.
  - Completion criteria: Domain, API und PostgreSQL können Facts und Rules
    ohne Evidence round-trip verarbeiten; die Initialmigration enthält keine
    Evidence-Spalten und bestehende Entwicklungsdatenbanken müssen ohne
    Rückwärtskompatibilität neu angelegt werden; ProposedChange kann
    weiterhin transiente Review-Evidenz tragen; Visibility, Knowledge, Rules
    und Goals bleiben ansonsten unverändert.
  - Resolution: Implemented and verified on 2026-08-10.

- `STORY-008` **Initialen StoryState erzeugen**
  - Uid: 81ab605d-775a-4a69-8335-6054a82712de.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: Story-Initialisierung.
  - Priority: Important.
  - Dependencies: `STORY-005`.
  - Goal: Aus GameConfiguration, einem anfänglichen freien Userprompt und
    dem im Player Mode vom User angelegten Charakter eine normalisierte
    Eröffnungsprosa und daraus einen vollständigen transienten StoryState
    erzeugen, bevor ein WorldState existiert.
  - Completion criteria: `StoryInitialization` trennt Initialprompt von
    regulären Spielerzügen; Player Mode verlangt genau einen
    PlayerCharacterSeed und Director Mode verbietet ihn; First und Second
    Person sind im Director Mode ungültig; ungültige Kombinationen scheitern
    vor dem Modellaufruf; ein eigener typisierter Modellport erhält keine
    WorldState- oder StoryState-Eingabe; die Application liefert einen
    vollständigen StoryState ohne Turns und ohne Persistenz; ein explizit
    aktivierter LM-Studio-Live-Test verwendet den erforderlichen Charakter,
    prüft den StoryState und gibt Request und Ergebnis als JSON aus;
    technische Modellfehler bleiben sichtbare typed Failures.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-015` **Kontextauswahl für einen regulären Storyzug**
  - Uid: 83d1d342-4741-4e04-a36f-52d78fd13c55.
  - Type: Task.
  - Parent: `STORY-006`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Story-Workflow.
  - Priority: Important.
  - Dependencies: `TASK-014`.
  - Goal: Aus dem vollständigen GameState und der Spielereingabe einen
    deterministischen, erklärbaren und budgetierten Ausschnitt auswählen,
    den der folgende Story-Modellaufruf als Kontext erhält.
  - Completion criteria: Eine zusammengesetzte Application-Operation
    delegiert an einzeln testbare Schritte für Grundgerüst, Namenserkennung,
    Schauplatzbevölkerung, Ein-Hop-Erweiterung, zugehörige
    Fakten/Wissen/Ziele und Budgetierung; gleicher Zustand und gleiche
    Eingabe liefern dasselbe Ergebnis; der Eingabezustand bleibt
    unverändert; die Auswahl filtert nicht nach Visibility; die
    Budgetkappung bleibt referenziell geschlossen; kein Modellaufruf und
    keine Persistenz finden statt.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-009` **Initial-Extraction-Port und JSON-Schema anbinden**
  - Uid: 88f43e23-5fc0-4603-a2be-0bd81e3c24d8.
  - Type: Task.
  - Parent: `STORY-009`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: LLM-Verträge und LM-Studio-Adapter.
  - Priority: Important.
  - Dependencies: `STORY-005`, `TASK-007`.
  - Goal: Einen providerneutralen Initial-Extraction-Vertrag und einen
    LM-Studio-Structured-Output-Pfad für Entitäten, Beziehungen und Fakten
    implementieren.
  - Completion criteria: Der technische Request übermittelt das geschlossene
    JSON-Schema; der Adapter liefert ausschließlich typisierte Candidates
    oder sichtbare LLMErrors; unbekannte Felder, falsche Typen, ungültige
    Enums, Text statt JSON, leere oder abgeschnittene Antworten und
    Providerfehler sind getestet; Rohantworten überschreiten die
    Adaptergrenze nicht.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-012` **Live-Diagnose und Gesamtverifikation ergänzen**
  - Uid: 8aa17ce6-af18-4d36-a87a-042fa9816745.
  - Type: Task.
  - Parent: `STORY-009`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: LLM-Live-Test und Integration.
  - Priority: Important.
  - Dependencies: `TASK-011`.
  - Goal: Den vollständigen transienten Initialisierungsablauf mit bewusst
    aktiviertem LM Studio nachvollziehbar prüfen und offline reproduzierbar
    absichern.
  - Completion criteria: Der Opt-in-Live-Test druckt beide exakten Requests
    einschließlich Modell, Optionen und Response-Schema, beide
    Modellantworten sowie StoryState und WorldState; Extraction verwendet
    Temperatur 0.1 ohne Tokenlimit; ohne Aktivierungsflag erfolgt kein
    externer Aufruf; mit Aktivierungsflag läuft der Test erfolgreich gegen
    das bereitgestellte LM Studio und ein Skip zählt nicht als
    Live-Nachweis; deterministische Tests und das vollständige
    Standardprofil bestehen.
  - Resolution: Implemented and verified on 2026-08-10.

- `STORY-007` **Extraktion erstellen**
  - Uid: 915ef208-6bbe-49b7-ba00-175d90af40bb.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-07.
  - Area: WorldState-Extraktion und Story-Workflow.
  - Priority: Important.
  - Dependencies: `STORY-001`, `STORY-002`, `STORY-006`.
  - Goal: Aus der erzeugten Story-Prosa strukturierte
    WorldState-Änderungskandidaten extrahieren, fachlich validieren und
    gemeinsam mit dem abgeschlossenen StoryTurn atomar übernehmen.
  - Completion criteria: Technisch valide Extraktionsdaten werden in
    typisierte, noch nicht freigegebene Kandidaten überführt. Referenzen,
    Domain-Invarianten, Revisionen und fachliche Plausibilität werden
    geprüft; unbestätigte oder teilweise fehlerhafte Ergebnisse schreiben
    keinen kanonischen Zustand. Nur ein vollständiger, freigegebener Turn
    persistiert den StoryTurn und die resultierende GameState-Revision
    gemeinsam.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-047` **Header-Menü mit Login-Status**
  - Uid: 9b8611d0-05ad-4f9f-b699-1481ab8f3e1b.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: Web-Frontend.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Kopfbereich kennt den Anmeldestatus und bietet Anmelden, Menü
    und Abmelden an.
  - Completion criteria: 1. Stiller `check-sso` beim Start ohne
    Weiterleitung. 2. Anonym: „Anmelden“; angemeldet: Menü mit Benutzername,
    Geschichten, Neue Geschichte, für Admins Einstellungen, und „Abmelden“.
    3. Landing-Page bleibt ohne Login erreichbar.
  - Resolution: Confirmed by the project owner on 2026-10-06.

- `STORY-001` **Fachliche Domain-Entities für den Storygame-Zustand**
  - Uid: a8b73da9-e950-4439-a73f-5d9dbb14a5ac.
  - Type: Story.
  - Parent: `EPIC-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Einen technologieunabhängigen Domain-Kern aus `GameRun` und
    revisioniertem `GameState` definieren. Der GameState trennt die
    partielle Konfiguration, die strukturierte Welt einschließlich Goals und
    die konkrete Turn-Chronologie, ohne LLM-, API- oder
    Persistenzabhängigkeiten.
  - Completion criteria: GameRun, Mitgliedschaften, GameConfiguration,
    WorldState, Goals, StoryTurns und StorySummary besitzen verständliche
    Verantwortlichkeiten und fachliche Invarianten. Goals liegen
    ausschließlich im WorldState; der StoryState enthält nur abgeschlossene
    Turns, aktuelle Zusammenfassung und Zugnummer; automatisierte Domain-
    und Architekturtests sichern die Regeln.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-002` **WorldState mit Entitäten und kanonischen Beziehungen modellieren**
  - Uid: abc38fec-c6f3-4625-bf25-b73a1ce9a19c.
  - Type: Task.
  - Parent: `STORY-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: `TASK-001`.
  - Goal: Figuren, Orte, Gegenstände, Kreaturen und Fraktionen sowie ihre
    Beziehungen, Fakten, Wissen, Weltregeln und Haupt- beziehungsweise
    Nebenziele im WorldState abbilden.
  - Completion criteria: Entitäten und Goal-Referenzen sind konsistent.
    Beziehungen wie Aufenthaltsort, Besitz, Behälter, Zugehörigkeit und
    soziale Verbindung referenzieren nur vorhandene Entitäten. Goals
    unterscheiden `main` und `side` sowie `open`, `completed` und `failed`;
    Inventar wird aus Besitzbeziehungen abgeleitet.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `STORY-011` **Web-Frontend-Grundgerüst**
  - Uid: b01e3b37-689b-4afa-b33a-2f8d7f19f132.
  - Type: Story.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-08-18.
  - Area: Repo-Struktur und Web-Frontend.
  - Priority: Important.
  - Dependencies: `TASK-029`.
  - Goal: Das Repo in Subprojekte gliedern (`Backend/`, `Frontend-Web/`,
    Platz für spätere Subprojekte wie Mobile oder Keycloak) und ein
    minimales, echt gegen die Backend-API sprechendes
    React/Vite/TypeScript-Grundgerüst anlegen — Runs-Liste, Vorlage starten,
    Zug spielen.
  - Completion criteria: `src/`, `tests/`, `configs/`, `prompts/`,
    `pyproject.toml`, `requirements.txt`, `Dockerfile`, `.env.example`
    liegen unter `Backend/`; `compose.yaml`, `story-starter`,
    `.devcontainer/` bleiben am Root und funktionieren unverändert
    (verifiziert: `cd Backend && pytest` — 405 Tests grün; `docker compose
    build`; `./story-starter` mit funktionierendem `GET /health`, inklusive
    behobenem fehlenden `COPY prompts` im Dockerfile). Backend erlaubt CORS
    für den Vite-Dev-Server (`STORY_GAME_CORS_ALLOWED_ORIGINS`).
    `Frontend-Web/` enthält einen typisierten API-Client (`client.ts`,
    `types.ts`), einen `useApiRequest`-Hook für Lade-/Fehlerzustände und
    drei Screens (Runs-Liste, Vorlage starten, Zug spielen) ohne Router und
    ohne OpenAPI-Codegen (bewusste MVP-Entscheidungen, siehe
    `Frontend-Web/README.md`). Live gegen echtes Docker-Backend verifiziert:
    CORS-Preflight, Runs-Liste lädt echte Daten, Formular-Fehler
    (`invalid_candidate_reference`) wird korrekt als Fehler-Banner
    angezeigt. Ein vollständiger Klick-Durchlauf bis zum gespielten Zug
    wurde wegen unzuverlässiger lokaler Modellantworten nicht abschließend
    live bestätigt — die Turn-Play-Logik selbst ist nicht anders verifiziert
    als durch Code-Review und TypeScript-Typprüfung.
  - Resolution: Confirmed by the project owner on 2026-08-19.

- `TASK-021` **Kandidaten fachlich prüfen und freigeben**
  - Uid: b7bda89a-dbe8-448f-9773-f796e98eb95b.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Story-Workflow.
  - Priority: Important.
  - Dependencies: `TASK-020`.
  - Goal: Den unbestätigten Kandidaten in einen freigegebenen Änderungssatz
    überführen. Dieser Pfad ist der gemeinsame Trichter, auf den später auch
    spezialisierte Extraktionsvarianten münden.
  - Completion criteria: Handles und lokale Referenzen werden gegen die
    aktuelle Revision aufgelöst, neue Entitäten erhalten erst dabei stabile
    IDs; ein transienter `ProposedChangeSet` entsteht als Zwischenstufe, an
    der Reviewevidenz hängen kann. Unbekannte oder doppelte Referenzen,
    nicht vorhandene zu entfernende Beziehungen, Revisionskonflikte und
    Domainverstöße verwerfen jeweils den gesamten Vorschlag; es entsteht
    kein Teilzustand und kein Retry. Die Domain-Invarianten werden über
    einen verworfenen Trockenlauf geprüft, statt in der Application
    nachgebaut zu werden. Erfolg liefert genau einen `ApprovedChangeSet`.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-034` **Vorgeschlagene Fortsetzungsoptionen als zweistufige Chips anzeigen (Frontend)**
  - Uid: bd760532-743d-4c44-9eeb-aa8e72ed5afa.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-09-17.
  - Area: Web-Frontend.
  - Priority: Important.
  - Dependencies: `TASK-033`.
  - Goal: Die Play-UI ([Play.tsx](Frontend-Web/src/routes/Play/Play.tsx))
    zeigt die von `TASK-033` gelieferten Fortsetzungsoptionen als klickbare
    Chips neben dem bestehenden Freitextfeld an. Zweistufiges
    Klickverhalten: ein erster Klick auf eine Option übernimmt ihren Text in
    das Freitextfeld (weiterhin frei editierbar), ein zweiter Klick auf
    dieselbe, jetzt aktive Option löst das Absenden aus (wie der bestehende
    Absende-Button/`handleSubmitTurn`). Das ergänzt die Freitexteingabe,
    ersetzt sie nicht. Zusätzlich, als Vorbedingung: `TASK-033` hat
    `RunProposalModel.opening_narration` durch `continuation.narration`
    ersetzt (Breaking Change); der bestehende Wizard-Flow
    ([wizardSlice.ts](Frontend-Web/src/features/wizard/wizardSlice.ts),
    [types.ts](Frontend-Web/src/api/types.ts)) liest noch das alte flache
    Feld und muss auf `continuation.narration` umgestellt werden, sonst
    liest der Wizard nach dem Backend-Deploy `undefined` statt der
    Eröffnungserzählung.
  - Completion criteria: Chips (`Chip`-Komponente,
    [Chip.tsx](Frontend-Web/src/components/Chip/Chip.tsx)) rendern aus
    `continuation.options` der `playTurn`-Antwort. Ein aktiver/ausgewählter
    Zustand einer Option ist visuell erkennbar (`aria-pressed`). Erster
    Klick befüllt den `input`-State; zweiter Klick auf die aktive Option
    ruft `handleSubmitTurn`/`usePlayTurnMutation` auf. Klick auf eine andere
    Option, während bereits eine aktiv ist, ersetzt Feldinhalt und aktive
    Auswahl statt direkt abzusenden. Manuelles Editieren des Freitextfelds
    bleibt jederzeit möglich und deaktiviert eine zuvor aktive Option. Tests
    (Vitest/RTL) belegen das zweistufige Klickverhalten.
    `wizardSlice.ts`/`types.ts` (und alle weiteren Konsumenten von
    `RunProposalModel`/`TurnResultModel`) lesen
    `continuation.narration`/`continuation.options` statt des entfernten
    `opening_narration`; bestehende Wizard-Tests, die noch die alte Feldform
    fabrizieren (`apiSlice.test.ts`, `Wizard.test.tsx`), sind entsprechend
    angepasst. Bewusst ausgeklammert: Chips bei der allerersten Eröffnung —
    `GameDocument` (aus `loadRun`/`startPlaythrough`, das, was der
    Play-Screen beim initialen Laden erhält) liefert keine
    `continuation.options`; dieses Feld existiert nur in `RunProposalModel`
    (vor Bestätigung im Wizard) und `TurnResultModel` (nach einem gespielten
    Zug). Chips erscheinen daher erst ab dem ersten gespielten Zug;
    Eröffnungs-Chips wären ein separater Folge-Task (Backend-Erweiterung von
    `startPlaythrough`/`GameDocument`).
  - Resolution: Confirmed by the project owner on 2026-09-17. Scope reduced
    during planning: opening-turn chips deferred (see completion criteria)
    because `GameDocument` doesn't carry continuation options; implemented
    and merged into `development` (commit `17c444d`, merge commit in
    `development`), 133/133 frontend tests, typecheck and lint pass.

- `TASK-001` **Domain-Grundtypen und Aggregatgrenzen festlegen**
  - Uid: cc5dab8a-9e38-443d-b7b6-770df913d471.
  - Type: Task.
  - Parent: `STORY-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die technologieunabhängigen Grundtypen und die Grenze zwischen
    `GameRun` und revisioniertem `GameState` mit `GameConfiguration`,
    `WorldState` und `StoryState` festlegen.
  - Completion criteria: IDs, Revisionen, Run-Status, Mitgliedsrollen und
    Sichtbarkeit sind typisiert und validiert. Evidenz gehört ausschließlich
    zu transienten Application-Vorschlägen und nicht zu kanonischen Facts
    oder WorldRules. Die Verantwortlichkeiten sind dokumentiert; die Domain
    importiert keine Datenbank-, API- oder LLM-spezifischen Typen.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-005` **Domain-Invarianten und Storygame-Beispielfälle testen**
  - Uid: d6d8c9f8-c0c6-4a81-a214-0acbaead7e65.
  - Type: Task.
  - Parent: `STORY-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: `TASK-004`.
  - Goal: Die fachlichen Regeln des Domain-Kerns deterministisch absichern
    und anhand eines kleinen zielorientierten Storygame-Szenarios prüfen.
  - Completion criteria: Tests decken IDs, Mitgliedschaften,
    Referenzkonsistenz, Sichtbarkeit, Wissen, Besitz, Goals,
    Turn-Chronologie und Revisionskonflikte ab. Das Beispiel kann Almas, ein
    Hauptziel und einen abgeschlossenen Turn konsistent in den nächsten
    GameState überführen.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-014` **Szenenzeiger im WorldState einführen**
  - Uid: e079ec64-a8ec-419b-a1b6-916d044bc4cf.
  - Type: Task.
  - Parent: `STORY-006`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Domainmodell, Persistenz, API und LLM-Integration.
  - Priority: Important.
  - Dependencies: `STORY-002`, `STORY-009`, `TASK-009`.
  - Goal: Den aktuellen Schauplatz der Erzählung als eigene geordnete
    Aussage im WorldState führen, damit die Kontextauswahl eines Storyzugs
    nicht auf Ableitungen aus Aufenthaltsbeziehungen angewiesen ist.
    Aufenthaltsbeziehungen sagen, wo eine Entität ist; der Szenenzeiger
    sagt, wohin die Erzählung blickt. Im Director Mode fallen beide legitim
    auseinander. Dieser Task erweitert ausdrücklich den mit `TASK-009`
    bestätigten Initial-Extraction-Vertrag: der Kandidat besteht nicht mehr
    nur aus Entities, Links und Facts, sondern zusätzlich aus geordneten
    lokalen Schauplatzreferenzen. Autoritative Quelle für den erweiterten
    Vertrag bleibt `.harness/architecture/llm-integration.md` Abschnitt 6a;
    `TASK-009` wird als abgeschlossene Historie nicht rückwirkend
    umgeschrieben.
  - Completion criteria: `WorldState.scene_location_ids` ist eine geordnete,
    duplikatfreie Liste vorhandener Orte mit `primary_scene_location()`;
    PostgreSQL speichert sie relational und revisionsgebunden in
    `world_scene_locations`; die API überträgt sie als UUID-Liste; die
    Initial-Extraction liefert geordnete lokale Schauplatzreferenzen, und
    unbekannte, doppelte oder nicht auf einen Ort zeigende Referenzen
    verwerfen den gesamten Kandidaten;
    `.harness/architecture/llm-integration.md` Abschnitt 6a ist entsprechend
    erweitert; die Begründung gegen Redundanz ist dokumentiert; bestehende
    Entwicklungsdatenbanken müssen ohne Upgrade-Migration neu angelegt
    werden; die vollständige Verifikation einschließlich PostgreSQL besteht.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `TASK-010` **Initial-Candidate in WorldState überführen**
  - Uid: e725b4fb-a402-4338-8b87-9cc8952a4351.
  - Type: Task.
  - Parent: `STORY-009`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-10.
  - Area: WorldState-Initialisierung.
  - Priority: Important.
  - Dependencies: `TASK-008`, `TASK-009`.
  - Goal: Lokale Candidate-Referenzen und den vertrauenswürdigen
    PlayerCharacterSeed all-or-nothing in einen vollständigen transienten
    WorldState überführen.
  - Completion criteria: Die Application erzeugt StableIds und im Player
    Mode die einzige PLAYER-Entität; Modellcharaktere sind optional und
    neutral; reservierte, doppelte oder unbekannte Referenzen sowie
    Domainfehler verwerfen den gesamten Candidate; Visibility nutzt nur den
    technischen Public-Default und Knowledge, Rules und Goals bleiben leer.
  - Resolution: Implemented and verified on 2026-08-10.

- `TASK-023` **Rollierende Zusammenfassung erzeugen**
  - Uid: e77daf92-a49a-4a4e-bd87-1fe4344b0f6e.
  - Type: Task.
  - Parent: `STORY-007`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-17.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: `TASK-022`.
  - Goal: Nach einem abgeschlossenen Zug die fortlaufende Zusammenfassung
    der bisherigen Geschichte erzeugen und mit dem Zug persistieren.
  - Completion criteria: Ein eigener Port und ein neuer Prompt-Task im Paket
    existieren; `GenerationTask.SUMMARY` war bereits konfiguriert, der
    Prompt-Task fehlte. Der Zug übergibt die erzeugte Zusammenfassung an den
    atomaren Commit. Ein Fehlschlag der Zusammenfassung bricht den Zug
    **nicht** ab: Prosa und Änderungen werden regulär persistiert, und der
    typisierte Fehler bleibt über das Zugergebnis sichtbar. Der dauerhafte
    Logeintrag, an dem sich wiederkehrende Fehlschläge erkennen lassen,
    steht noch aus und gehört zu `TASK-024`.
  - Resolution: Confirmed by the project owner on 2026-08-18. Subsequent
    state: `TASK-032` replaced the single rolling summary with an
    append-only chain of immutable `StorySummarySegment` values. This
    historical item remains unchanged as the original decision record; the
    current behavior is documented in the domain, persistence, and
    story-generation documentation.

- `TASK-003` **StoryState als konkrete Turn-Chronologie modellieren**
  - Uid: efbeea17-bf6c-43ab-92bf-3829454d9987.
  - Type: Task.
  - Parent: `STORY-001`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-08-04.
  - Area: Domainmodell.
  - Priority: Important.
  - Dependencies: `TASK-002`.
  - Goal: Die konkrete Geschichte als Folge vollständig abgeschlossener
    StoryTurns mit einer aktuellen rollierenden Zusammenfassung und
    Zugnummer modellieren.
  - Completion criteria: StoryTurns enthalten `player_input`, Erzählung,
    Sequenz, Basis- und Ergebnisrevision sowie Abschlusszeitpunkt. Sequenzen
    sind lückenlos; Goals, Chapters, Scenes, StoryThreads und ein
    zusätzliches StoryEvent sind nicht Teil des StoryState.
  - Resolution: Confirmed by the project owner on 2026-08-18.

- `EPIC-003` **test_entry**
  - Uid: 029c0648-542f-4dd8-906d-43de029aebf0.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Testeintrag, um die Cloud-Funktionalität des Backlogs zu prüfen.
    Er kann nach dem Test gelöscht werden.
  - Completion criteria: 1. Der Eintrag erscheint nach dem Sync mit Uid und
    Label im ToDo-Viewer.
  - Deleted: 2026-10-22.

- `TASK-050` **test_entry**
  - Uid: 7ead047f-b3f1-405f-b07f-9b39168c7491.
  - Type: Task.
  - Parent: `STORY-014`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Testtask unter der Teststory, um die Cloud-Funktionalität des
    Backlogs zu prüfen.
  - Completion criteria: 1. Der Task erscheint nach dem Sync unter der
    Teststory.
  - Deleted: 2026-10-22.

- `STORY-014` **test_entry**
  - Uid: dd739af4-9a85-4886-8fc1-ef9c22038530.
  - Type: Story.
  - Parent: `EPIC-003`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Teststory unter dem Testepic, um die Cloud-Funktionalität des
    Backlogs zu prüfen.
  - Completion criteria: 1. Die Story erscheint nach dem Sync unter dem
    Testepic.
  - Deleted: 2026-10-22.

- `EPIC-004` **test_entry**
  - Uid: 049c090f-abaa-4ee7-94fd-3b6b02c8371d.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Testeintrag, um die Cloud-Funktionalität des Backlogs zu prüfen.
    Er kann nach dem Test gelöscht werden.
  - Completion criteria: 1. Der Eintrag erscheint nach dem Sync mit Uid und Label im ToDo-Viewer.
  - Deleted: 2026-10-22.

- `STORY-015` **test_entry**
  - Uid: bc0d26a4-8df1-4bbd-9690-e12a98c0a6ab.
  - Type: Story.
  - Parent: `EPIC-004`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Teststory unter dem Testepic, um die Cloud-Funktionalität des
    Backlogs zu prüfen.
  - Completion criteria: 1. Die Story erscheint nach dem Sync unter dem Testepic.
  - Deleted: 2026-10-22.

- `TASK-051` **test_entry**
  - Uid: c2e7a2ee-ee9b-4ba4-9849-5a87419c1b7b.
  - Type: Task.
  - Parent: `STORY-015`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Testtask unter der Teststory, um die Cloud-Funktionalität des
    Backlogs zu prüfen.
  - Completion criteria: 1. Der Task erscheint nach dem Sync unter der Teststory.
  - Deleted: 2026-10-22.

- `TASK-045` **Einstellungsseite für Prompts und Modelle**
  - Uid: 1bcf8cf4-250e-4ac0-86ff-ebd82eb99469.
  - Type: Task.
  - Parent: `STORY-013`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: Web-Frontend (Einstellungen).
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Admins bearbeiten Prompts und Modellwahl auf einer
    Einstellungsseite.
  - Completion criteria: 1. `/settings` ist nur für Admins erreichbar. 2.
    Tabs Modelle, Aufgaben, Optionen und Direktiven mit eingeklappten
    Einträgen. 3. Bearbeiten, Zurücksetzen (einzeln und je Art) und Verlauf
    mit Datum und Autor. 4. Textfeld wächst mit dem Inhalt.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-043` **Versionierte System-Prompts mit Admin-Rolle und Admin-API**
  - Uid: 5bb2fa27-f1e9-4b10-88dc-e902cbcf8e28.
  - Type: Task.
  - Parent: `STORY-013`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: LLM-Integration, Persistenz, API.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die System-Prompts liegen versioniert in der Datenbank und lassen
    sich nur mit der Keycloak-Rolle `admin` über eine API lesen, ändern und
    zurücksetzen.
  - Completion criteria: 1. Tabelle `system_prompts` (append-only, eine
    aktive Version), Seed aus TOML beim ersten Start. 2. Rolle `admin` wird
    aus dem Token gelesen, Admin-Endpunkte antworten ohne Rolle mit 403. 3.
    Lesen, Speichern, Verlauf und Reset über `/api/v1/admin/prompts`. 4.
    Änderungen wirken ab dem nächsten Zug.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-046` **Optionen für Genre, Ton und Prosastil anlegen und entfernen**
  - Uid: 630a086f-3d08-468c-b6d8-122a4fb17a7d.
  - Type: Task.
  - Parent: `STORY-013`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: API, Persistenz und Web-Frontend (Einstellungen).
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Admins legen eigene Optionen für Genre, Ton und Prosastil an und
    entfernen sie wieder.
  - Completion criteria: 1. `POST/DELETE /api/v1/admin/prompts/options` nur
    für diese drei Kategorien. 2. Neue Option steht sofort im Wizard-Katalog
    und wird nie Standard. 3. Entfernen nur für selbst angelegte, nicht mehr
    gewählte Optionen. 4. UI mit „Neue Option“, Badge „Eigene“ und Rückfrage
    beim Entfernen.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-036` **Leere `continuation_options` zulassen statt den ganzen LLM-Call scheitern zu lassen**
  - Uid: 7c5552d0-7b5e-4e2e-8a42-3737f9c6239f.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-09-21.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: `TASK-033`.
  - Goal: `TASK-033` validiert `continuation_options` in
    `StoryGenerationData` und `InitialStoryText`
    ([llm/contracts.py](Backend/src/story_game/application/llm/contracts.py))
    hart als nicht-leer (`ValueError` bei leerem Tupel). Das ist strenger
    als die zugehörige Architekturregel in
    `.harness/architecture/llm-integration.md` §5/§5a, die den Optionssatz
    nur als "MAY also contain" führt. Liefert ein Modell legitim eine
    Erzählung ohne sinnvolle Fortsetzungsoptionen — etwa einen Ende-Beat
    oder eine Szene ohne echte Handlungsalternativen —, scheitert dadurch
    der gesamte Zug, statt lediglich ohne Optionen auszukommen. Zu
    entscheiden und umzusetzen ist, ob ein leerer Optionssatz auf
    Contract-Ebene zulässig wird und wie sich API und Play-UI
    ([Play.tsx](Frontend-Web/src/routes/Play/Play.tsx), Chip-Anzeige aus
    `TASK-034`) in diesem Fall verhalten.
  - Completion criteria: Entschieden und dokumentiert ist, ob
    `continuation_options` leer sein darf und ob Contract und
    Architekturregel (§5/§5a) danach übereinstimmen. Falls leer zulässig:
    Die Validierung in den Contracts und den Provider-Wires
    ([narration_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/narration_wire.py))
    lässt ein leeres Tupel zu, ohne den Erzähl-Call fehlschlagen zu lassen;
    die API-Schemas (`ContinuationModel` in
    [schemas/runs.py](Backend/src/story_game/api/schemas/runs.py))
    übertragen eine leere Liste; die Play-UI rendert in diesem Fall schlicht
    keine Chips und bleibt über das Freitextfeld voll bedienbar. Tests
    belegen den leeren Fall auf Contract-, Wire-, API- und Frontend-Ebene.
  - Summary: Ein Zug soll nicht scheitern, nur weil das Modell keine
    Fortsetzungsvorschläge liefert. Ob das die Ursache der abbrechenden Züge
    ist, ist noch offen; die Notizen sammeln Diagnose und Vorschläge.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-048` **Umschaltbare Ausgabe (Fließtext/Chat) und Szenenbilder pro Zug**
  - Uid: 997dd728-7f93-4578-a653-8a8136cab9bb.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: Web-Frontend (Play).
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Spielansicht lässt sich zwischen Fließtext und Chat
    umschalten, und Szenenbilder erscheinen pro Zug und Version.
  - Completion criteria: 1. Toggle in der Szenen-Kopfzeile, Wahl bleibt im
    Browser. 2. Chat-Ansicht mit Modell links und Eingaben rechts. 3.
    Fließtext zeigt das Bild des sichtbaren Zuges, Chat hängt es an die
    Antwort seines Zuges. 4. Pfeile blättern durch Versionen eines Zuges.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `STORY-013` **System-Prompts und Modellwahl zur Laufzeit verwalten (Admin)**
  - Uid: b0b4f6a9-15b6-4c6f-901d-e27b22475b5a.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: Story-Workflow, LLM-Integration, API und Web-Frontend
    (Einstellungen).
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ein Admin kann die System-Prompts und die Modellwahl je Task in
    der Anwendung ansehen, ändern, zurücksetzen und mit Verlauf
    nachvollziehen, ohne das Backend neu zu starten oder Dateien zu
    bearbeiten.
  - Completion criteria: 1. System-Prompts und Modellwahl liegen versioniert
    in der Datenbank (append-only, eine aktive Version), beim ersten Start
    aus TOML übernommen. 2. Admin-Endpunkte sind nur mit der Keycloak-Rolle
    `admin` erreichbar (sonst 403). 3. Eine Einstellungsseite `/settings`
    bearbeitet Prompts, Modelle, Optionen und Direktiven mit Zurücksetzen
    und Verlauf. 4. In Genre, Ton und Prosastil lassen sich Optionen anlegen
    und entfernen. 5. Änderungen wirken ohne Neustart. 6. Technische Doku
    und Tagesbericht sind aktuell.
  - Summary: Nachträglich erfasste Arbeit vom 5.10.2026: Prompts und
    Modellwahl wandern aus Dateien in die Datenbank und werden über eine
    Admin-Einstellungsseite bearbeitbar.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-044` **Versionierte Modellwahl je Task mit Admin-API**
  - Uid: b7a9a9e0-2ded-4aea-ba9a-6176c48262e6.
  - Type: Task.
  - Parent: `STORY-013`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-10-05.
  - Area: LLM-Integration, Persistenz, API.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Modell, Temperatur und maximale Ausgabelänge je Task sind
    versioniert in der Datenbank und über eine Admin-API änderbar.
  - Completion criteria: 1. Tabelle `llm_task_settings` (append-only), Seed
    aus `llm.toml`. 2. Laufzeit-Resolver liest Wahl und Katalog bei jedem
    Aufruf. 3. `/api/v1/admin/models` mit Lesen, Speichern, Verlauf und
    Reset, nur Rolle `admin`. 4. Nur Katalogmodelle des Tasks sind wählbar.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-056` **Regeln für gesicherte Eingabe, Hintergrund-Zug und Zurückspulen anpassen**
  - Uid: 1b9a69b4-40d0-48ac-8894-5bdaeb6fb41f.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die verbindlichen Architekturregeln erlauben, die Spielereingabe
    vor dem Zug zu speichern, den Zug im Hintergrund auszuführen und einen
    Run auf den Stand vor einem Prompt zurückzuspulen, ohne halbfertige
    LLM-Ergebnisse zu speichern.
  - Completion criteria: 1. `architecture/persistence.md` Regel 2 erlaubt
    eine vorab gespeicherte Spielereingabe mit Status (pending, done,
    failed, archived) außerhalb von GameState und GameRun; halbfertige
    LLM-Ergebnisse werden weiterhin nie gespeichert.
    2. `architecture/persistence.md` Regel 3 regelt das Zurückspulen:
    spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Szenenbilder
    werden archiviert statt gelöscht; der zurückgespulte Stand entsteht als
    neue Revision (Kopie des alten Snapshots).
    3. `architecture/story-turn.md` beschreibt die Eingabe als vorgelagerten
    Schritt, die Ausführung im Hintergrund, Wiederholung nur über die
    Eingabe-ID und höchstens eine Eingabe pending pro Run.
    4. Der Projekteigentümer hat den Regeltext freigegeben.
  - Summary: Erst die Regeln umbauen, damit Eingabe-Sicherung, Hintergrund-Zug
    und „Ab hier neu erzählen“ regelkonform umgesetzt werden können.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `STORY-016` **Storyzug im Hintergrund, Eingabe geht nie verloren**
  - Uid: 1453795c-d738-4b6d-bb90-e5068e53382c.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Important.
  - Dependencies: `TASK-056`.
  - Goal: Eine abgeschickte Spielereingabe wird sofort gespeichert und
    überlebt Fehler, Timeouts, Neuladen und Neustarts. Der Zug läuft im
    Hintergrund; das Frontend zeigt den Fortschritt und bei einem Fehler
    eine verständliche Meldung, bei einem Timeout eine Timeout-Warnung.
  - Completion criteria: 1. Ein neuer Prompt ist gespeichert, bevor das
    erste LLM aufgerufen wird; ein schon gespeicherter Prompt wird nie
    doppelt gespeichert.
    2. `POST /runs/{run_id}/turns` antwortet sofort mit 202 und der
    Eingabe-ID; der Status ist über einen eigenen Endpoint abfragbar.
    3. Ein fehlgeschlagener Zug hinterlässt die Eingabe mit Status failed,
    Fehlerart und Meldung; ein LLM-Timeout wird als Timeout mit dem
    Zeitlimit gemeldet.
    4. Nach Neuladen der Seite sind laufende und fehlgeschlagene Eingaben
    sichtbar.
    5. Nach einem Backend-Neustart hängt keine Eingabe dauerhaft auf
    pending.
  - Summary: Prompt sofort sichern, Zug im Hintergrund rechnen, Frontend
    fragt den Status ab und zeigt Fehler und Timeouts an.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-057` **Spielereingabe sofort speichern**
  - Uid: c6208500-4a08-466b-a375-fff78597c06a.
  - Type: Task.
  - Parent: `STORY-016`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Important.
  - Dependencies: `TASK-056`.
  - Goal: Spielereingaben haben eine eigene Persistenz mit Status (pending,
    done, failed, archived), Fehlerart und Fehlermeldung; ein gespeicherter
    Zug verweist auf seine Eingabe.
  - Completion criteria: 1. Migration für die Eingabe-Tabelle und den
    Verweis vom Zug auf die Eingabe; bestehende Züge werden migriert.
    2. Application-Ports und Postgres-Adapter zum Anlegen, Statuswechsel
    und Lesen der Eingaben eines Runs.
    3. Der Commit eines Zugs setzt die Eingabe atomar auf done.
    4. Tests für Anlegen, Statuswechsel, Commit und Migration.
  - Summary: Spielereingaben werden vor dem ersten LLM-Aufruf mit Status
    gespeichert; ein gespeicherter Zug verweist auf seine Eingabe.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-058` **Storyzug im Hintergrund ausführen (Backend/API)**
  - Uid: 742abe46-293a-4760-92e3-e436a3656aad.
  - Type: Task.
  - Parent: `STORY-016`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Important.
  - Dependencies: `TASK-057`.
  - Goal: Ein Zug wird angenommen, seine Eingabe gespeichert und der
    LLM-Ablauf in einem Hintergrund-Thread ausgeführt; Ergebnis und Fehler
    sind über die Eingabe-ID abfragbar.
  - Completion criteria: 1. `POST /runs/{run_id}/turns` speichert die
    Eingabe und antwortet mit 202 und der Eingabe-ID.
    2. Ein Status-Endpoint liefert pending, done (mit Zugergebnis und
    Fortsetzungsoptionen) oder failed (mit Fehlerart und Meldung).
    3. Eine zweite Eingabe, während eine pending ist, wird mit 409
    abgelehnt.
    4. Ein LLM-Timeout erscheint als eigene Fehlerart mit dem konfigurierten
    Zeitlimit in Sekunden.
    5. Beim Start des Backends werden verwaiste pending-Eingaben auf failed
    („abgebrochen“) gesetzt.
    6. Tests für Annahme, Erfolg, Fehler, Timeout, 409 und Aufräumen beim
    Start.
  - Summary: Eine Eingabe wird gespeichert, der Zug läuft im Hintergrund,
    das Ergebnis oder der Fehler ist über die Eingabe-ID abfragbar.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-059` **Hintergrund-Zug im Frontend anzeigen**
  - Uid: ce0c8632-eae7-404e-bc8b-60d07cde2bf3.
  - Type: Task.
  - Parent: `STORY-016`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Important.
  - Dependencies: `TASK-058`.
  - Goal: Das Frontend zeigt eine abgeschickte Eingabe sofort an, fragt
    ihren Status ab und zeigt das Ergebnis oder den Fehler, auch nach
    Neuladen der Seite.
  - Completion criteria: 1. Nach dem Absenden erscheint der Prompt sofort
    mit „wird erzählt…“; das Eingabefeld ist bis zum Ende gesperrt.
    2. Der Status wird regelmäßig abgefragt; bei done erscheint der Zug mit
    Fortsetzungsoptionen.
    3. Bei failed bleibt der Prompt mit Fehlermeldung sichtbar; ein Timeout
    wird als Timeout-Warnung mit Zeitlimit angezeigt.
    4. Nach Neuladen sind pending- und failed-Eingaben wieder sichtbar und
    eine laufende Abfrage wird fortgesetzt.
    5. Frontend-Tests für Absenden, Abfrage, Erfolg, Fehler und Timeout.
  - Summary: Das Frontend zeigt den Prompt sofort an, fragt den Status ab
    und zeigt Ergebnis, Fehler oder Timeout, auch nach Neuladen.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `STORY-017` **Ab hier neu erzählen**
  - Uid: 8efa8a53-37ab-4aa6-83cd-f3c58dc2f200.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `STORY-016`.
  - Goal: Im Singleplayer kann der Spieler an jedem Prompt „Ab hier neu
    erzählen“ wählen, den Prompt unverändert oder geändert übernehmen und
    die Geschichte ab dort neu erzählen lassen. Alles Spätere wird
    archiviert, nicht gelöscht.
  - Completion criteria: 1. Der Run wird auf den Stand vor dem gewählten
    Prompt zurückgespult (neue Revision als Kopie des alten Snapshots);
    spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Szenenbilder
    sind archiviert.
    2. Unveränderter Prompt: dieselbe Eingabe wird wieder pending und nicht
    neu gespeichert. Geänderter Prompt: die alte Eingabe wird archiviert,
    die neue tritt an ihre Stelle.
    3. Danach läuft der Zug wie gewohnt im Hintergrund.
    4. Funktioniert auch an einem fehlgeschlagenen Prompt.
    5. Nur im Singleplayer erlaubt; im Multiplayer abgelehnt.
  - Summary: Button an jedem Prompt, der die Geschichte bis dahin
    zurückspult und ab dort neu erzählt, wahlweise mit geändertem Prompt.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-060` **Run auf den Stand vor einem Prompt zurückspulen (Backend)**
  - Uid: 56e1cce5-a99d-4b76-a32a-e35c1f66b9bf.
  - Type: Task.
  - Parent: `STORY-017`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `STORY-016`.
  - Goal: Eine Application-Operation spult einen Singleplayer-Run atomar auf
    den Stand vor einer gewählten Eingabe zurück und archiviert alles
    Spätere.
  - Completion criteria: 1. Neue Revision als Kopie des Snapshots vor der
    gewählten Eingabe; Revisionen bleiben fortlaufend.
    2. Spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Szenenbilder
    sind archiviert und erscheinen nicht mehr im geladenen Zustand.
    3. Die Eindeutigkeit der Zugnummer gilt nur noch für aktive Züge.
    4. Typisierte Ablehnung im Multiplayer und bei pending-Eingabe.
    5. Alles in einer Datenbank-Transaktion; Tests für Erfolg, Ablehnungen
    und Atomarität.
  - Summary: Migration 011, `rewind` im Store und das Leaf
    `RewindStoryToInput`: spult einen Singleplayer-Run atomar auf den Stand vor
    einer Eingabe zurück und archiviert alles Spätere.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-061` **Neu erzählen mit gleicher oder geänderter Eingabe (Backend/API)**
  - Uid: 827cbacc-2001-4d63-b31b-5817edcdc13a.
  - Type: Task.
  - Parent: `STORY-017`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-060`.
  - Goal: Ein Endpoint startet „Ab hier neu erzählen“ für eine gespeicherte
    Eingabe, optional mit geändertem Text, und führt den Zug im Hintergrund
    aus.
  - Completion criteria: 1. Ohne neuen Text wird dieselbe Eingabe wieder
    pending, ohne neue Speicherung.
    2. Mit neuem Text wird die alte Eingabe archiviert und die neue an ihre
    Stelle gespeichert.
    3. Zurückspulen und Hintergrund-Zug laufen wie in den abhängigen Tasks;
    die Antwort ist 202 mit Eingabe-ID.
    4. Tests für beide Varianten, für fehlgeschlagene Eingaben und für
    Ablehnungen.
  - Summary: Der Endpoint „Ab hier neu erzählen“ spult einen Singleplayer-Run
    auf eine gespeicherte Eingabe zurück und erzählt den Zug im Hintergrund
    neu, mit gleichem oder geändertem Text. Zurückspulen und Eingabe passieren
    in einer Transaktion, damit nach einem Absturz kein Run ohne offene
    Eingabe bleibt.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-062` **Button „Ab hier neu erzählen“ im Frontend**
  - Uid: e442d163-04fe-4707-b373-2773def3de97.
  - Type: Task.
  - Parent: `STORY-017`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-059`, `TASK-061`.
  - Goal: Jeder Prompt im Singleplayer hat einen Button „Ab hier neu
    erzählen“, mit dem der Text vor dem Neu-Erzählen bearbeitet werden kann.
  - Completion criteria: 1. Button an jedem Prompt, nur im Singleplayer
    sichtbar.
    2. Dialog mit vorausgefülltem, bearbeitbarem Prompt und Hinweis, wie
    viele spätere Züge archiviert werden.
    3. Nach Bestätigung verschwinden die späteren Züge und der Zug läuft wie
    ein neuer Hintergrund-Zug.
    4. Frontend-Tests für unveränderten und geänderten Prompt.
  - Summary: Jeder Prompt im Singleplayer hat einen Icon-Button „Ab hier neu
    erzählen“. Ein Klick übernimmt den alten Prompt in das Eingabefeld, zeigt,
    wie viele spätere Züge archiviert werden, und erzählt nach dem Absenden
    als Hintergrund-Zug neu; der geänderte Text ersetzt den alten.
  - Resolution: Umgesetzt, verifiziert und vom Projekteigentümer am
    2026-12-17 bestätigt.

- `TASK-040` **Bildprompt-Stil pro Bildmodell-Profil steuern**
  - Uid: b2e024c2-24ad-45a4-ace9-15cd0171db34.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-10-04.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Wie lang und wie der Bildprompt geschrieben wird (lang für
    Z-Image, kurz für SDXL-Derivate), hängt an einem Modellprofil statt an
    einer festen Konfiguration. Die erste Version kennt nur den Schalter
    Refine an/aus mit Kurzprompt.
  - Completion criteria: Modellprofile (Stil, maximale Wortzahl,
    Negativ-Prompt) sind konfigurierbar und werden je gewähltem Modell
    angewendet; Tests; Doku aktualisiert.
  - Summary: Modellabhängiger Bildprompt-Stil statt fester
    Refine-Kurzprompt-Regel.
  - Resolution: Abgelehnt vom Projekt-Owner am 2026-12-17, weil die Story
    `STORY-018` den Inhalt abdeckt (Prompt-Stil je Modell im Katalog,
    Negativ-Prompt in der Admin-Einstellung nur für Modelle mit Guidance
    über 0, Wortlimit über die bestehende Konfiguration).

- `TASK-073` **Fortsetzungsvorschläge des letzten Zugs persistieren**
  - Uid: 6c6f460f-1980-4a0d-b786-e6b92eff6c52.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die zuletzt erzeugten Fortsetzungsvorschläge (`continuation_options`)
    bleiben erhalten und werden nach einem Neuladen der Seite wieder
    angezeigt. Bisher sind sie laut `TASK-033` bewusst transient (nur in der
    Antwort des Zugs bzw. der Eröffnung) und gehen beim Neuladen verloren;
    der Spieler sieht dann keine Vorschläge mehr, obwohl der Zug noch offen ist.
  - Completion criteria: 1. Der letzte Satz Vorschläge (auch der Eröffnung)
    steht in einer Spalte am Run, wird im selben Commit wie der Zug bzw. beim
    Anlegen des Runs geschrieben und über `GET /runs/{run_id}` geliefert; nur
    der letzte Satz gilt.
    2. Nach einem Neuladen zeigt das Frontend die Vorschläge wieder an; nach
    „Ab hier neu erzählen“ sind sie geleert und der neu erzählte Zug setzt sie
    neu; ein fehlgeschlagener Zug ändert sie nicht.
    3. Die Vorschläge bleiben nicht kanonisch: weder in `GameRun`/`GameState`/
    `StoryTurn` noch in Kontext, Extraktion oder Zusammenfassung;
    `llm-integration.md` §5/§5a ist dazu ergänzt (Owner hat zugestimmt).
    4. Tests für Speichern, Laden, Ersetzen, Zurückspulen und Anzeige nach dem
    Neuladen; Doku aktualisiert.
  - Summary: Die Fortsetzungsvorschläge sollen ein Neuladen der Seite
    überleben, statt zu verschwinden.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18.

- `TASK-074` **Logzeilen einem Zug und Modellaufruf zuordnen, prod-Lecks schließen**
  - Uid: b423daa4-a492-46bb-82b3-4c7be98ece35.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Alle Logzeilen eines Zugs tragen `run_id` und `input_id`, jeder
    Modellaufruf eine `call_id`, der Startfluss eine `proposal_id`; das
    prod-Log gibt keine vom Modell geschriebenen Ref-Werte mehr aus und
    httpx-Statuszeilen verschwinden.
  - Completion criteria: 1. Diagnose-Events überschreiben die
    Kontext-`run_id` nicht mehr mit `null` (Test).
    2. `llm.call` und `llm.response_invalid` tragen eine eindeutige
    `call_id` (Test).
    3. `proposal_item_dropped` nennt die Form der Ref, nicht ihren Wert
    (Test).
    4. httpx loggt nur noch ab WARNING.
  - Summary: Logzeilen lassen sich einem Zug und einem Modellaufruf
    zuordnen; Namen aus der Geschichte landen nicht mehr im normalen Log.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Statt einer
    `proposal_id` ordnet eine `request_id` je HTTP-Anfrage die Zeilen des
    Spielstarts zu (Plan); `link_quantity_dropped` loggt ebenfalls nur die
    Ref-Form und die `call_id`.

- `TASK-064` **Szenenbild-Erzeugung als Composite umbauen (verhaltensgleich)**
  - Uid: 783b2aed-a462-4364-8f33-a2cefbad4b8e.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: `GenerateSceneImage` wird ohne Verhaltensänderung in einen Top-Level
    Composite mit Composite Level 1 und Leaves zerlegt, damit die späteren
    Erweiterungen (Prompt-Stile, Anweisungen, LoRAs) als eigene Teile statt
    als Verzweigungen in einer Klasse entstehen.
  - Completion criteria: 1. Charakterisierungstests halten den heutigen Ablauf
    fest (Reihenfolge, Kurzprompt nur bei Refine, Kürzung auf Maximalwörter,
    alle Fehlerarten) und sind vor dem Umbau grün.
    2. `GenerateSceneImage.apply(job)` hat unverändert Signatur und Ergebnis;
    intern delegiert es an `ComposeImagePrompt` (Composite Level 1) und
    `RenderImage` (Leaf).
    3. Die Charakterisierungstests laufen nach dem Umbau unverändert grün;
    Architekturtests grün.
    4. Der Interface-Katalog nennt die neuen Operationen.
  - Summary: Reiner Umbau des Bildablaufs in kleine Teile, damit alles Weitere
    sauber anschließt; das Verhalten bleibt gleich.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in 9c43616; Charakterisierungstests und Architekturtests grün.

- `TASK-065` **Bildkatalog: Typen, TOML-Parser, Persistenz und Import**
  - Uid: 255648a1-1223-4623-9d27-095d3291bdf9.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Bildmodelle und Bild-LoRAs sind application-eigene Typen, werden aus
    der gemeinsamen lokalen Katalogdatei (TOML) geparst, in Postgres
    gespeichert und per Operation importiert und gelesen.
  - Completion criteria: 1. `ImageModelEntry`, `ImageLoraEntry`, `PromptStyle`
    und `ImageCatalogData` existieren in `application/image_catalog` ohne
    Infrastrukturimport.
    2. `TomlImageCatalogParser` liest nur Modelle mit `kind = "t2i"` und
    `adapter = "modal"` und LoRAs mit mindestens einem solchen Modell; alles
    andere steht mit Grund in `skipped`; ungültige Dokumente liefern
    `ImageCatalogError`.
    3. Migration, `PostgresImageCatalogStore` und die Ports
    `ImageCatalogReader`/`ImageCatalogWriter` sind getestet; der Import ist
    ein Upsert und löscht nichts.
    4. `ImportImageCatalog` und `ListImageCatalog` laufen mit Test-Doubles und
    liefern typisierte Ergebnisse.
    5. Tests nutzen erfundene Fixtures, keine echten Katalogdaten.
  - Summary: Katalog der Bildmodelle und LoRAs: lesen, speichern, importieren.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in 3da0ed1; Tests mit erfundenen Fixtures.

- `TASK-066` **Admin-Bildeinstellung: versionierte Auswahl, Prüfregeln und Admin-API**
  - Uid: 6c31eea2-35cb-4a0c-b8ec-c022ea9bce17.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-065`.
  - Goal: Der Admin legt Bildmodell, LoRAs, Refine und Negativ-Prompts als
    versionierte Einstellung fest; die Auswahlregeln werden im Backend
    erzwungen und über Admin-Endpunkte (Katalog lesen, importieren,
    Einstellung lesen/ändern/Verlauf) angeboten.
  - Completion criteria: 1. `ImageGenerationSetting` und
    `validate_image_generation_setting` prüfen Modell, LoRA-Art und Zuordnung,
    Gewichtsgrenzen, Doppelte, `max_loras` und Refine-Angaben und liefern
    typisierte Fehler.
    2. Versionierte Ablage (append-only, genau eine aktive Version) mit Autor
    und Zeit; ohne Version gilt der Fallback.
    3. Endpunkte unter `/api/v1/admin/image` sind nur mit Rolle `admin`
    erreichbar (sonst 403) und im OpenAPI-Schema beschrieben.
    4. Tests für Regeln, Operationen, Persistenz und API.
  - Summary: Admin-Seite im Backend: Katalog importieren und Bildmodell, LoRAs
    und Refine versioniert festlegen.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in db38121; Admin-API unter /api/v1/admin/image.

- `TASK-067` **Bildprompt-Paket: Stil-Aufgaben, Zusatz-Prompt, Einschränkungen und Bildstil je Genre**
  - Uid: 08d2b0a5-1e98-47b0-884d-f5a6893285f5.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-064`.
  - Goal: Das Prompt-Paket kennt eine Aufgabe für Bildprompts aus kurzen
    Begriffen, zwei Admin-Direktiven (Zusatz-Prompt, Einschränkungen) und
    einen optionalen Bildstil je Genre-Option; alles ist versioniert und in
    den Prompt-Einstellungen editierbar und kommt über typisierte Resolver zur
    Bildprompt-Erzeugung.
  - Completion criteria: 1. Aufgabe `scene_image_prompt_tags` und Direktiven
    `image_additions` und `image_restrictions` stehen im Paket `story.base`;
    der Loader lehnt weiterhin Unbekanntes ab.
    2. Der neue Eintragstyp `image_style` (Schlüssel `<category>/<option>`)
    ist ladbar, speicherbar, versioniert, per Admin-API editierbar und folgt
    dem Lebenszyklus der Option (Archivieren behält, Löschen entfernt).
    3. `SceneImagePromptResolver`, `CompactImagePromptResolver` und
    `SceneImageGenreStyleResolver` liefern Aufgabe, Direktiven und Genre-Stil
    typisiert.
    4. `compose_system_prompts` baut die Systemprompts in fester Reihenfolge;
    Tests belegen Reihenfolge und Fehlen.
    5. Techdoc und Prompt-Scope-Doku sind aktualisiert.
  - Summary: Prompt-Paket um Tags-Aufgabe, Zusatz-Prompt, Einschränkungen und
    Bildstil je Genre erweitert.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in e7658cd.

- `TASK-068` **Bild nach Plan erzeugen: Prompt-Stil, Anweisungen, LoRAs und Refine aus der Admin-Einstellung**
  - Uid: 5f0b4d75-04bb-4774-b177-a45617b37692.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-064`, `TASK-065`, `TASK-066`, `TASK-067`.
  - Goal: `RequestSceneImage` löst die Admin-Einstellung zu einem
    unveränderlichen `ImageGenerationPlan` auf und speichert ihn am Bild; die
    Erzeugung folgt dem Plan: Prompt-Stil des Modells, Anweisungen der LLM,
    Trigger-Wörter, LoRAs und Refine. Spieler-Optionen und die Modellliste von
    Modal entfallen.
  - Completion criteria: 1. `RequestSceneImage` erzeugt den Plan aus
    Einstellung und Katalog oder aus dem Fallback und speichert ihn (Migration
    der Tabelle `scene_images`).
    2. `ComposeImagePrompt` schreibt den Prompt nach `PromptStyle` mit
    Anweisungen; Kurzprompt nur bei Refine und Stil SENTENCES; Trigger-Wörter
    stehen im Hauptprompt.
    3. `ModalSceneImageRenderer` sendet `loras: [{file, weight}]` und die
    Negativ-Prompts aus der Anfrage; `list_models` und `/models` entfallen.
    4. `SceneImageOptions` und Modell/Refine-Felder im POST sowie die
    Modellfelder der Capabilities entfallen (Breaking Change der API,
    dokumentiert).
    5. Tests für Planauflösung, Sequenz je Stil, Trigger-Wörter und Wire-Body.
  - Summary: Die Bilderzeugung folgt dem Admin-Plan: Stil, Anweisungen, LoRAs
    und Refine; Spieler-Optionen entfallen.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in e567ef6; Breaking Change der Szenenbild-API dokumentiert.

- `TASK-069` **Frontend: Spieler-Knopf ohne Auswahl und Admin-Seite „Bilder“**
  - Uid: 805a2692-833b-4b3b-a465-40cbd815657b.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-066`, `TASK-067`, `TASK-068`.
  - Goal: Der Play-Screen erzeugt Bilder ohne Auswahlfelder; die Einstellungen
    bekommen für Admins den Bereich „Bilder“ (Katalogimport, Modell, LoRAs,
    Refine, Negativ-Prompts, Verlauf), und die Prompt-Einstellungen zeigen
    Zusatz-Prompt, Einschränkungen und den Bildstil je Genre.
  - Completion criteria: 1. `SceneImageControls` zeigt nur den Erzeugen-Knopf
    und den Status; kein Modell-, Refine- oder Stärke-Feld.
    2. Der Bereich „Bilder“ ist nur für Admins sichtbar und deckt Import,
    Modellwahl, LoRA-Auswahl (nur kompatible, mit Gewicht, Trigger-Wörtern,
    Sensibel-Marker, Maximum), Refine und Negativ-Prompts ab.
    3. Die Prompt-Einstellungen listen die Direktiven
    `image_additions`/`image_restrictions` und die Bildstile je Genre und
    erlauben Bearbeiten, Zurücksetzen und Verlauf.
    4. Vitest-Tests für Spieler und Admin, Fehler- und Ladezustände.
  - Summary: Weniger beim Spieler, mehr beim Admin: Oberfläche für die neue
    Bildsteuerung.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in eea0375 und d3f237a (LoRA-Zeilen mit Stärke und Trigger-Wörtern).

- `TASK-070` **Bildsteuerung: Integrationstest, Doku und Betrieb**
  - Uid: 4023e5a3-4209-4d59-bd3a-edc33307a086.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: `TASK-068`, `TASK-069`.
  - Goal: Der ganze Ablauf vom Katalogimport bis zum Render-Aufruf mit LoRAs
    ist mit Fakes getestet, die Doku und die Interface-Kataloge sind aktuell,
    und die lokale Katalogdatei bleibt aus Git heraus.
  - Completion criteria: 1. Ein Integrationstest spielt Import, Einstellung,
    Bildanfrage, Prompt-Schreiben je Stil und Render-Aufruf mit Fakes durch.
    2. `.gitignore` enthält `*.local.toml`; ein neutrales
    `Backend/configs/image-catalog.example.toml` mit erfundenen Einträgen
    dokumentiert das Format.
    3. Techdocs (Konfiguration, Szenenbilder, HTTP-API, Architektur) und die
    Interface-Kataloge sind aktualisiert; Tagesbericht geschrieben.
  - Summary: Abschluss der Bildsteuerung: Ende-zu-Ende-Test, Doku,
    `.gitignore` und Beispieldatei.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Umgesetzt in 2639568 und 5f0e30d. Live-Test gegen Modal steht in TASK-041 aus.

- `TASK-075` **Debug-Log in Analyse- und Inhaltsdatei trennen**
  - Uid: 7b2737ac-7a18-4601-9656-5d747018cbd4.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-074`.
  - Goal: Im Modus `debug` schreibt die Anwendung eine Analysedatei
    (nur IDs, Zähler, Typen, Codes, Hashes) und eine Inhaltsdatei (Prompts,
    Roh-Antworten, Narration, Eingabe, Projektion, Ref-Werte, Belege), die
    über `content_id` verknüpft sind.
  - Completion criteria: 1. Der Port `DiagnosticsLog` hat eine eigene
    Methode für Inhalte, die eine `content_id` liefert.
    2. Bestehende `trace()`-Aufrufe mit Prosa und das Roh-Logging im
    OpenAI-kompatiblen Client gehen in die Inhaltsdatei.
    3. Pfade und Rotation beider Dateien sind in `[logging]` konfigurierbar.
    4. Ein Wächtertest findet in der Analysedatei keine Prosa- oder
    Namensmarker eines Fake-Spiels.
    5. Das Logging ist als Baukasten aufgebaut: ein parametrisierter
    Schreiber (Datei, Format, Rotation), ein Verteiler je Kanal, das Profil
    wird im Logmodul aus diesen Bausteinen zusammengesteckt; im Code gibt es
    keine `debug_enabled`-Abfragen und keine `isinstance`-Kette mehr.
  - Summary: Der Debug-Modus schreibt zwei Dateien: eine harmlose zum
    Auswerten und eine mit den eigentlichen Texten.
  - Resolution: Implemented, verified and confirmed by the project owner on
    2026-12-18.

- `TASK-077` **Domänen-Ablehnungen mit Code und betroffenem Item melden**
  - Uid: 9c5513c4-3e4b-4f9a-b31a-197d14921a1b.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-074`.
  - Goal: Verwirft die Domäne einen Vorschlag, nennt das Log einen stabilen
    Code, das verursachende Vorschlags-Item, die Typen von Quelle und Ziel
    und wie viele weitere Items mit verworfen wurden.
  - Completion criteria: 1. Domänenfehler der Weltinvarianten tragen einen
    stabilen Code und die betroffene ID (Test).
    2. Die Freigabe ordnet die ID dem Vorschlags-Item zu und loggt Code,
    Typen und Verlustzahl (Test).
    3. Bestehende Fehlertexte für Nutzer bleiben unverändert.
  - Summary: Bei einer abgelehnten Weltänderung sieht man genau, welche
    Beziehung gegen welche Regel verstoßen hat.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18. Zusätzlich
    behoben: Domänenfehler beim Zusammenbau einer Änderung (z. B.
    Beziehung auf sich selbst) führen zu einer Ablehnung statt zu einer
    Ausnahme.

- `TASK-076` **Prompt, Antwort und Vorschlag strukturell protokollieren**
  - Uid: 5c70267b-c7e9-4bc4-8657-98bcf07132cf.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-075`.
  - Goal: Die Analysedatei zeigt den technischen Aufbau jedes Prompts, den
    Struktur-Fingerabdruck jeder Antwort und jedes Item eines
    Extraktionsvorschlags mit Ref-Formen, Typen und abgeleiteten Prüfungen.
  - Completion criteria: 1. Prompt: Paket-ID/-Version, Direktiven-IDs,
    Schema, Optionen, Abschnittslängen und -Hashes, Projektion als Handles
    mit Typen und Link-Tripeln (Test).
    2. Antwort: Fingerabdruck auch bei Erfolg (Test).
    3. Vorschlag: je Item Bereich, Index, Art, Ref-Formen, aufgelöste Typen,
    neu/bestehend (Test).
    4. Abgeleitete Prüfungen: Ref passt auf Name/Alias eines Handles,
    neue Entität dupliziert einen Namen, Beleg steht wörtlich in der
    Narration (Test).
  - Summary: Das Analyse-Log zeigt, was das Modell technisch vorgeschlagen
    hat und wo es typischerweise danebenliegt, ohne Story-Text.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18.

- `TASK-085` **Szenenbild in der Lightbox echt zoomen und verschieben**
  - Uid: dc033d67-f703-4541-b159-6f8c0d8ae72f.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Neben dem Vergrößern lässt sich das Szenenbild in der Lightbox
    stufenlos zoomen und verschieben, damit man Details genau ansehen kann.
  - Completion criteria: 1. Mausrad und Pinch zoomen auf den Zeiger bzw. die
    Finger (1× bis 8×), Ziehen verschiebt das Bild und bleibt im Bildrand.
    2. Es gibt Buttons Vergrößern, Verkleinern und Zurücksetzen, die Tasten
    `+`, `-`, `0` und einen Doppelklick (1× und 2,5×). 3. Ein Zieh-Vorgang
    schließt die Lightbox nicht. 4. Die Zoom-Rechnung ist als reine Funktion
    getestet.
  - Summary: Echter Zoom mit Verschieben in der Bild-Lightbox, ohne neue
    Bibliothek.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18.

- `TASK-086` **Szenenbild als Chat-Hintergrund mit Deckkraft-Schieber**
  - Uid: 9172a41c-0f4b-49d3-b344-f80da8094964.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: In der Chat-Ansicht legt ein Schalter in der Kopfzeile das jeweils
    passende Szenenbild als Hintergrund hinter den Chat; ein Schieber regelt,
    wie stark Blasen, Text und Boxen das Bild überdecken.
  - Completion criteria: 1. Das Icon neben dem Ansichts-Umschalter schaltet
    den Hintergrund an und aus; es zeigt das Bild, das im Fluss gilt (wie
    beim Fließtext, beim Scrollen wechselnd, am Ende das neueste). 2. Der
    Schieber erscheint nur bei aktivem Hintergrund, regelt die Deckkraft von
    „weg“ bis „voll sichtbar“; der Standardwert ist das Maximum (heutiges
    Aussehen). 3. Der Zustand wird nicht gespeichert und ist nach Neuladen
    oder Seitenwechsel zurückgesetzt. 4. Tests decken Schalter, Schieber und
    Bildwahl ab.
  - Summary: Chat-Hintergrund aus dem Szenenbild, an- und ausschaltbar, mit
    Deckkraft-Schieber für die Chat-Elemente.
  - Resolution: Bestätigt vom Projekt-Owner am 2026-12-18.

- `TASK-038` **WorldState (Figurenaussehen, Ort) in den Szenenbild-Prompt aufnehmen**
  - Uid: 707f182c-bb51-41f4-8384-77b7b20868f3.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-04.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Bildprompt-Writer bekommt in einem zweiten Schritt zusätzlich
    relevante WorldState-Daten (Aussehen der anwesenden Figuren, aktueller
    Schauplatz), damit Figuren über mehrere Bilder konsistent aussehen. Der
    erste Schritt sieht bewusst nur die Zugtexte.
  - Completion criteria: Der Application-Layer wählt die relevanten
    WorldState-Daten für den Bildprompt aus (Szenenort, anwesende Figuren)
    und reicht sie als eigenes typisiertes Feld an den Prompt-Writer; Tests
    belegen Auswahl und Prompt-Aufbau; Doku aktualisiert.
  - Summary: Figuren- und Ortsbeschreibung aus dem WorldState als zweiter
    Schritt in den Bildprompt, für konsistente Figuren.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-090` **Neue Figuren im Zug als Akteure anlegen; Szene nur als Ort**
  - Uid: 22b60799-c2df-49ec-a796-ea97ad8df8bb.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Figuren, die ein Zug neu einführt, bekommen wie beim Spielstart die
    neutrale Akteursrolle. So können sie Gegenstände besitzen (`possesses`)
    und andere kennen (`knows`); heute wird das abgelehnt und verwirft den
    ganzen Zug. Zusätzlich sagt der Extraktions-Prompt eindeutig, dass die
    Szene ein Ort ist und keine Figur.
  - Completion criteria: 1. Ein Testzug mit einer neuen Figur, die einen
    Gegenstand besitzt und eine bekannte Figur kennt, wird angenommen.
    2. Neue Orte, Gegenstände, Kreaturen und Fraktionen bleiben ohne
    Akteursrolle (Kreaturen und Fraktionen folgen in `TASK-081`).
    3. Der Extraktions-Prompt (Original und alle Prompt-Sätze) beschreibt
    `scene` wie beim Spielstart: die Orte, an denen der Zug spielt,
    wichtigster zuerst; nur Orte, niemals Figuren oder Gegenstände.
    4. Bestehende Spielstände werden nicht nachgezogen (Entscheidung des
    Owners, nur ein Testlauf vorhanden); das ist in der Doku vermerkt.
    5. Das Verhalten ist in `llm-integration.md` bzw. der Doku festgehalten.
  - Summary: Ein neuer Händler im Zug soll seine Ware besitzen dürfen; heute
    scheitert daran fast jeder Zug, der neue Figuren einführt. Dazu wird klar
    gesagt, dass die Szene ein Ort ist.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-091` **Ungültige Einträge einzeln verwerfen und protokollieren statt den ganzen Zug**
  - Uid: 1db8d1ab-4e67-4e08-adc3-f6460430f84a.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Verletzt ein Eintrag des Änderungsvorschlags eine Regel, wird nur
    dieser Eintrag verworfen (samt Einträgen, die von ihm abhängen), der Rest
    des Zugs wird übernommen. Jeder verworfene Eintrag landet im Log: Bereich,
    Position, Regel-Code textfrei in der Analysedatei, der Text des Eintrags
    nur in der Inhaltsdatei. So bleibt nachvollziehbar, was schiefging.
  - Completion criteria: 1. Ein Testzug mit einem ungültigen und mehreren
    gültigen Einträgen: Die gültigen werden festgeschrieben, der ungültige
    nicht.
    2. Hängt ein Eintrag an einem verworfenen (z. B. Beziehung zu einer
    verworfenen neuen Entität), wird er mit verworfen und ebenfalls geloggt.
    3. Je verworfenem Eintrag eine textfreie Analysezeile mit Bereich,
    Position und Regel-Code und eine Inhaltszeile mit dem Eintrag, über eine
    ID verknüpft.
    4. Die Architekturregeln der Freigabe sind geprüft; eine nötige Änderung
    ist vom Owner freigegeben und eingetragen.
    5. Das Verhalten ist in der Doku festgehalten.
  - Summary: Heute kippt ein einziger falscher Eintrag den ganzen Zug; künftig
    fällt nur der falsche Eintrag weg und steht im Log.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-082` **Lesbare Anzeige der Inhaltsdatei (Mini-Tool)**
  - Uid: 63cd08c0-5b88-4d4b-9e9b-230d9fad52bd.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ein eigenständiges Mini-Tool unter `tools/` zeigt
    `story-game.content.jsonl` für Menschen lesbar an: je Eintrag Kopf mit
    Zeit, Art und IDs, Prompt-Nachrichten nach Rolle mit echten
    Zeilenumbrüchen, Modellantworten ausgepackt und eingerückt, Reasoning
    getrennt. Filter nach `run_id`, `call_id`, `input_id`, `content_id`,
    Art und den letzten N Einträgen; Ausgabe ins Terminal oder als
    Markdown-Datei. Das Tool darf Backend-Klassen nutzen, das Backend kennt
    das Tool nicht.
  - Completion criteria: 1. `python -m tools.content_log_view` gibt einen
    echten Request und eine echte Rohantwort lesbar aus (Test mit
    Beispieldaten in `tools/tests`).
    2. Die Filter und die Markdown-Ausgabe sind getestet.
    3. Kaputte oder unbekannte Zeilen brechen die Ausgabe nicht ab.
    4. Kein Code unter `Backend/src` importiert das Tool.
    5. Die Nutzung ist in `docs/techdocs/operations/logging.md` beschrieben.
  - Summary: Mini-Tool, das Prompts und Modellantworten aus der Debug-
    Inhaltsdatei lesbar formatiert.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-084` **Denken der Modellaufrufe textfrei messen**
  - Uid: 88188bc1-3cf2-4090-bedd-d41b63c54ebc.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Für jeden Modellaufruf mit Denktext schreibt die Analysedatei eine
    Zeile `llm.reasoning_shape`, die zeigt, wie das Modell denkt (Länge,
    Wiederholungen, Verlauf, welche Teile der Aufgabe und welche Handles es
    wie oft erwähnt), ohne Text und ohne Namen, auch wenn der Aufruf am
    Limit abbricht. `tools/llm_log_report` fasst die Zeilen je Aufruftyp
    zusammen. Liefert Befunde für `TASK-083`.
  - Completion criteria: 1. Jede Antwort mit Denktext erzeugt genau eine
    Zeile `llm.reasoning_shape` mit den Feldern der Spec, auch bei
    `finish_reason: length`.
    2. Ein Wächtertest zeigt: Kein Wort des Denktexts außer den festen
    Schlüsselwörtern der Spec und Handles gelangt in die Zeile.
    3. `tools/llm_log_report` zeigt je Aufruftyp Mittelwerte und die
    häufigsten Schema-Felder.
    4. Tests für Zählung, Wiederholungserkennung und Verlauf sind grün; die
    Doku `docs/techdocs/operations/logging.md` beschreibt die Zeile.
  - Summary: Textfreie Messung, worüber und wie lange das Modell denkt,
    damit die Ursache der abgebrochenen Extraktion sichtbar wird.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-087` **Vergleichs-Tool: Basisrevision im Log, Laden, V0, Benchmarks und Report**
  - Uid: 820d157f-e59b-4588-bff8-6b32220ee1cf.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Schritt 1 der Spec von `STORY-020`: Die Analysedatei trägt die
    Basisrevision eines Zugs; das Tool `tools/extraction_bench` lädt
    gespeicherte Züge (Inhaltsdatei und Welt aus der Datenbank), spielt
    Variante V0 nach, schreibt textfreie Benchmarks und eine getrennte
    Inhaltsdatei und erzeugt einen Report.
  - Completion criteria: 1. `base_revision` steht textfrei in der
    Analysedatei, mit Test.
    2. `list`, `run --variants V0` und `report` funktionieren mit Test-Doppeln
    für Modell und Snapshot-Leser.
    3. Ein Wächtertest zeigt, dass die Benchmark-Datei keinen Text enthält.
    4. Doku des Tools beschreibt Aufruf und Felder.
  - Summary: Grundgerüst des Vergleichs-Tools mit der heutigen Variante V0.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-088` **Vergleichs-Tool: Varianten V1 (umgedreht) und V2 (zugeschnitten)**
  - Uid: 5e6e0de6-bda8-4447-ad99-ca4ae38dfbdd.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-087`.
  - Goal: Schritt 2 der Spec von `STORY-020`: Variante V1 (erst Ereignisse
    aus der Erzählung, dann Handles, dann Antwort) und V2 (V1 mit
    zugeschnittenem Weltausschnitt per Namenserkennung plus Namensliste)
    im Tool, mit Benchmarks wie V0.
  - Completion criteria: 1. V1 und V2 laufen über `run --variants`.
    2. Der Zuschnitt von V2 ist mit einer Test-Welt getestet (welche
    Einträge voll, welche nur als Namensliste).
    3. Benchmarks melden für V2, ob die Referenz Handles außerhalb des
    Ausschnitts nennt.
    4. Die Prompt-Texte stehen in der Doku des Tools.
  - Summary: Umgedrehte Aufgabe und zugeschnittener Weltausschnitt als
    Vergleichsvarianten.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `TASK-089` **Vergleichs-Tool: Variante V3 (zweistufig mit Register)**
  - Uid: 1d0eb189-4228-46ef-8d12-853abe6583c4.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-088`.
  - Goal: Schritt 3 der Spec von `STORY-020`: Variante V3 mit Schritt 1
    (Register, Ereignisse mit Handles), Nachschlagen ohne Modell und
    Schritt 2 (Änderungen), Benchmarks je Teilaufruf und gesamt.
  - Completion criteria: 1. V3 läuft über `run --variants V3` mit zwei
    Modellaufrufen je Lauf.
    2. Register und Nachschlagen sind mit einer Test-Welt getestet.
    3. Benchmarks zeigen beide Teilaufrufe und die Summe.
    4. Die Prompt-Texte stehen in der Doku des Tools.
  - Summary: Das Nachschlagewerk des Owners als Vergleichsvariante.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt.

- `STORY-021` **Log-Viewer übersichtlich machen: gezielt finden statt durchlesen**
  - Uid: 2c10c49a-e8cc-4b97-8ab4-b0359bf52961.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Der Log-Viewer (`./story-starter content-log`) ist die Stelle, an
    der der Owner beim Entwickeln nachsieht, was in einem Zug schiefging. Er
    soll so gestaltet sein, dass das Relevante schnell gefunden wird: neben
    der chronologischen Ansicht gezielte Ansichten (z. B. alle abgelehnten
    oder verworfenen Einträge, getrennt nach Beziehungen, Gegenständen,
    Figuren, Orten, Fakten, Szene), Hovertexte zu Codes und Feldern und eine
    deutlich ansprechendere Optik. Die verworfenen Einträge aus `TASK-091`
    werden hier angezeigt.
  - Completion criteria: 1. Eine Ansicht listet alle abgelehnten bzw.
    verworfenen Einträge über alle Züge, filterbar nach Bereich und Regel,
    jeweils mit Sprung zum Zug.
    2. Regel-Codes, Felder und Kennzahlen haben verständliche Hovertexte.
    3. Die chronologische Ansicht bleibt erhalten.
    4. Die Gestaltung ist vom Owner abgenommen (Screenshot oder Live-Ansicht).
    5. Das Tool bleibt eigenständig: das Spiel hängt nicht von ihm ab.
  - Summary: Der Log-Viewer soll so werden, dass man gesuchte Fehler schnell
    findet, statt lange Logs zu lesen; schöner, mit Erklärungen beim Drüberfahren
    und gezielten Listen, z. B. aller abgelehnten Einträge.
  - Resolution: Vom Projektinhaber am 2026-12-21 bestätigt (Gestaltung abgenommen).

- `TASK-093` **Status „nicht mehr aktiv“ für Fakten und Entitäten**
  - Uid: f206cfa8-f001-4d5f-9249-156fd84b113c.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Fakten und Entitäten können als nicht mehr aktiv markiert werden
    (mit Zugnummer). Sie bleiben als Historie im Weltzustand, fallen aber aus
    allen Eingaben für Prompts (Story, Extraktion und weitere) heraus. Die
    Welt-Ansicht zeigt sie abgesetzt als Historie.
  - Completion criteria: 1. Domänenoperationen markieren einen Fakt oder
    eine Entität als nicht mehr aktiv; die Invarianten bleiben gewahrt.
    2. Persistenz und API führen den Status mit Zugnummer.
    3. Kontextauswahl und Extraktions-Projektion übergehen nicht mehr aktive
    Einträge.
    4. Die Welt-Ansicht zeigt sie getrennt als Historie.
    5. Die Anwendung von Architekturregel 10 (Lebenszyklus) auf Weltdaten ist
    mit dem Owner geklärt.
    6. Tests und Techdocs sind aktualisiert.
  - Summary: Grundlage dafür, dass Dinge aus der Geschichte verschwinden,
    aber zum Nachvollziehen erhalten bleiben.
  - Resolution: Implemented, verified and confirmed by the project owner on
    2026-12-21.

- `TASK-094` **Verlust von Gegenständen durch die Extraktion vorschlagen**
  - Uid: 308c6f2b-6239-455d-a074-3b1ee4c82b55.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: `TASK-093`.
  - Goal: Die Zug-Extraktion erkennt, wenn ein Gegenstand weitergegeben oder
    abgelegt wird (Besitz endet, Gegenstand bleibt bei einer anderen Figur
    oder an einem Ort) und wenn er verbraucht oder zerstört wird (Gegenstand
    wird als nicht mehr aktiv markiert). Weitere Regeln für Gegenstände
    bleiben später möglich.
  - Completion criteria: 1. Der Extraktions-Prompt regelt Weitergeben,
    Ablegen, Verbrauchen und Zerstören.
    2. Das Schema der Zug-Extraktion kann eine Entität als nicht mehr aktiv
    vorschlagen; die Freigabe prüft und übernimmt es.
    3. Abgelegte Gegenstände erhalten einen Ort statt nur eines
    Zustandstexts.
    4. Tests decken beide Fälle ab.
  - Summary: Gegenstände können im Spiel den Besitzer wechseln, liegen
    bleiben oder ganz verschwinden.
  - Resolution: Implemented, verified and confirmed by the project owner on
    2026-12-21.

- `STORY-023` **Story-Einstellungen im laufenden Spiel ändern**
  - Uid: 3c2ec797-b846-48de-a3d6-d952a5f194f3.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-22.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Während eines laufenden Spiels lassen sich Erzählweise und übrige
    Auswahlen nur für dieses Spiel ändern, ohne eine neue Geschichte anzulegen.
  - Completion criteria: 1. Das Spiel hat einen Reiter „Story-Einstellungen“
    mit den Voreinstellungen, der eigenen Kombination, Genre, Ton,
    Inhaltsprofil, Erzählperspektive und Spielerfreiheit.
    2. Übernommene Änderungen gelten nur für dieses Spiel und ab dem nächsten
    Abschnitt.
    3. Während ein Abschnitt erzählt wird, lässt sich nichts übernehmen.
  - Summary: Länge, Stil und Ton mitten im Spiel umstellen.
  - Resolution: Vom Owner am 2026-12-22 als erledigt bestätigt.

- `TASK-095` **Szenen-Fakten beim Szenenwechsel ablaufen lassen**
  - Uid: 208eb2d8-adef-4018-b77c-c64da799c45e.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: `TASK-093`.
  - Goal: Die Extraktion ordnet jedem neuen Fakt eine Lebensdauer zu
    (momentan, Szene oder dauerhaft). Momentanes wird nicht gespeichert.
    Beim Szenenwechsel werden alle Szenen-Fakten nach einer festen Regel ohne
    Modellaufruf als nicht mehr aktiv markiert.
  - Completion criteria: 1. Fakten tragen eine Lebensdauer.
    2. Die Extraktion schlägt sie vor; als momentan eingeordnete Fakten
    verwirft die Freigabe und protokolliert sie.
    3. Ein Szenenwechsel markiert Szenen-Fakten als nicht mehr aktiv; die
    Regel ist als eigene Policy umgesetzt und getestet.
    4. Techdocs sind aktualisiert.
  - Summary: Was nur für die aktuelle Szene zählt, verschwindet automatisch,
    sobald die Szene wechselt.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-25 als erledigt
    bestätigt.

- `TASK-101` **Grundbeschreibung vor Momentaufnahmen schützen**
  - Uid: d96d63fe-bed2-4b46-949d-a232db910432.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die Beschreibung sagt, wer oder was eine Entität ist, und wird nicht
    mehr von einem einzelnen Zug durch die momentane Haltung ersetzt.
    Zustände halten nur Anhaltendes fest; Momentanes wird nicht gespeichert.
    Die langsame Veränderung einer Figur bleibt möglich und wird in
    `TASK-107` geplant.
  - Completion criteria: 1. Ein Zug ändert die Beschreibung einer vorhandenen
    Entität nicht; Antwortschema, Prompt und Freigabe passen zusammen.
    2. Anhaltende Änderungen wie eine Verletzung oder ein zerstörter Ort
    werden als Zustand festgehalten und einzeln ergänzt oder beendet; ein
    nicht genannter Zustand bleibt. Momentane Zustände werden nicht
    gespeichert, auch nicht bei Spielbeginn.
    3. Die Beschreibung einer neuen Entität sagt, wer oder was sie ist, nicht
    was sie gerade tut; das gilt auch bei Spielbeginn.
    4. Dauer und Antwortlänge des Entitäten-Aufrufs sind vorher und nachher
    gemessen.
    5. Tests, Interface-Docs und Techdocs sind aktualisiert.
  - Summary: Wer eine Figur ist, bleibt stehen, statt jeden Zug durch „dreht
    den Kopf zur Seite“ ersetzt zu werden.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-25 als erledigt
    bestätigt. Von zwei parallelen Umsetzungen blieb nach einem Vergleich die
    bessere (Backend 0.6.7). Dauer und Antwortlänge (Kriterium 4) werden im
    Testspiel gemessen (`TASK-104`).

- `TASK-102` **Unnötiges und Widersprüchliches ohne Modell verwerfen**
  - Uid: 30f2dd95-0003-415b-a0cf-e4004578e0b2.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: `TASK-101`.
  - Goal: Die Freigabe verwirft oder bereinigt nach festen Regeln, was in der
    Auswertung vom 2026-12-24 (`TASK-083`) offensichtlich falsch gespeichert
    wurde.
  - Completion criteria: 1. Ein Fakt oder eine Beziehung, die gleich schon
    aktiv ist, wird nicht noch einmal angelegt.
    2. Handles stehen nicht mehr in gespeicherten Texten; sie werden durch den
    Namen ersetzt.
    3. Körperteile einer Figur werden nicht als Gegenstand angelegt; ihr
    Eigentum wie ein Buch schon.
    4. Ein Gegenstand wird nicht stillgelegt, wenn derselbe Vorschlag ihn
    aktualisiert oder verknüpft.
    5. Der Aufenthaltsort einer Figur wird nur zusammen mit einem neuen
    entfernt.
    6. Jede verworfene oder bereinigte Stelle steht mit eigenem Code und ohne
    Modelltext im Log.
    7. Die nötige Ergänzung von `story-turn` Regel 4 ist vor der Umsetzung vom
    Owner freigegeben.
    8. Verbraucht ein Zug einen Gegenstand und nennt einen gleichnamigen
    neuen, wird der neue angelegt.
  - Summary: Einfache feste Regeln fangen ab, was das Modell trotz Prompt
    falsch macht, zum Beispiel eine Hand als Gegenstand.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-25 als erledigt
    bestätigt. Von zwei parallelen Umsetzungen blieb nach einem Vergleich die
    bessere (Backend 0.6.7).

- `TASK-039` **Szenenbild automatisch erzeugen (Policy)**
  - Uid: 78fe84cd-1a79-409c-ab50-a74ae96231a7.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-04.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ein Admin kann einschalten, dass alle x Züge automatisch ein
    Szenenbild entsteht. Der Play-Screen entscheidet nach jedem fertigen Zug
    anhand dieser Einstellung und nutzt denselben Aufruf wie der Button. Der
    manuelle Auslöser bleibt bestehen.
  - Completion criteria: 1. Eine globale Admin-Einstellung (an/aus, alle x
    Züge; Standard: aus, 5 Züge) wird gespeichert und ist auf der Admin-Seite
    „Bilder“ änderbar, auch ohne Bildkatalog.
    2. Ist sie an, startet der Play-Screen nach einem fertigen Zug ein Bild,
    wenn seit dem Zug des letzten Bildes mindestens x Züge vergangen sind;
    Bilder per Button und fehlgeschlagene Bilder zählen mit.
    3. Der Zug wird weder blockiert noch durch einen Fehler der Automatik
    beeinträchtigt; eine geänderte Einstellung gilt ab dem nächsten Zug.
    4. Tests decken Einstellung, Regel und Auslöser ab; die Doku ist aktuell.
  - Summary: Automatische statt nur manueller Bilderzeugung: ein Schalter mit
    Zuganzahl in den Admin-Einstellungen, ausgelöst vom Play-Screen.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-25 als erledigt
    bestätigt. Der Lauf gegen echtes Modal gehört zu `TASK-041`.

- `TASK-098` **Namenssperre in der Freigabe und Aliase nur ergänzen**
  - Uid: 6c30598a-2b18-429d-8497-0988503d4611.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Schlägt ein Zug eine neue Entität vor, die es unter diesem Namen
    schon gibt, wird sie nicht angelegt, sondern auf die vorhandene
    umgeleitet (`story-turn` Regel 4). Aliase gehen durch Updates nicht mehr
    verloren.
  - Completion criteria: 1. Neue Entität mit Name oder Alias einer aktiven
    oder einer früheren neuen gleicher Art wird nicht angelegt; ihre
    Beziehungen, Fakten und Szenenverweise zeigen auf diese. Figur und
    Kreatur gelten als gleiche Art, ein Klammerzusatz bei Figuren zählt nicht.
    2. Ein Gegenstand wird nur umgeleitet, wenn der vorhandene nicht jemand
    anderem gehört.
    3. Weitere Namen der umgeleiteten Entität werden Aliase der vorhandenen;
    ein Update ergänzt Aliase und leert sie nie.
    4. Jede Umleitung steht mit eigenem Grund und ohne Modelltext im Log.
    5. Tests decken Figur, Ort, Gegenstand mit und ohne anderen Besitzer,
    Alias-Treffer, abhängige Beziehungen und Fakten sowie die leere
    Alias-Liste ab.
  - Summary: Gleicher Name heißt gleiche Figur. Ein Zug kann keine zweite
    Figur mit demselben Namen mehr anlegen.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.4.

- `TASK-099` **Weltausschnitt der Extraktion nach der Erzählung bilden, mit Register aller Einträge**
  - Uid: a43e22f6-3a3a-453a-9081-32dbf12f7cc6.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: `TASK-055`.
  - Goal: Die Zug-Extraktion bekommt einen eigenen Weltausschnitt, der nach
    der neuen Erzählung gebildet wird und jeden aktiven Eintrag mindestens als
    Registerzeile enthält, damit das Modell Vorhandenes nennen kann, statt es
    neu anzulegen.
  - Completion criteria: 1. Jede aktive Entität steht mit Handle, Name, Art
    und Aliasen im Ausschnitt; volle Zeilen, Beziehungen und Fakten nur für
    in der neuen Erzählung Genanntes, die Spielerfigur, den Schauplatz und
    deren direkte Nachbarn.
    2. Der Ausschnitt für die Erzählung bleibt unverändert.
    3. Für lange Spiele gibt es eine Obergrenze; Gekürztes wird als solches
    gekennzeichnet und geloggt.
    4. Alle Teile der geteilten Extraktion nutzen dieselben Handles.
    5. Ein Test zeigt: Ein Gegenstand ohne Beziehung, den weder Eingabe noch
    vorige Erzählung nennen, steht trotzdem mit Namen im Ausschnitt.
  - Summary: Das Modell bekommt immer eine kurze Liste von allem, was es
    schon gibt. Daran scheiterte die Lampe.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.4.

- `TASK-100` **Extraktion fragt je neuer Entität, ob es sie schon gibt**
  - Uid: 42e95c4c-84ad-438d-8e0e-e3bc052bd29d.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: `TASK-098`, `TASK-099`.
  - Goal: Bei jeder neuen Entität gibt das Modell an, ob sie einem
    Eintrag des Registers entspricht. So werden auch Dubletten mit
    abweichendem Namen erkannt.
  - Completion criteria: 1. Das Antwortschema verlangt je neuer Entität
    direkt nach dem Namen ein Handle oder „keins“; der Prompt erklärt das
    Feld.
    2. Bei einem gültigen Handle gleicher Art wird wie bei der Namenssperre
    umgeleitet; bei einem unbekannten oder unpassenden Handle bleibt die
    Entität neu.
    3. Umleitungen über den Namen und über dieses Feld stehen mit
    unterscheidbarem Grund und ohne Modelltext im Log.
    4. Die nötige Ergänzung von `story-turn` Regel 4 ist vor der Umsetzung vom
    Owner freigegeben.
    5. Tests decken Treffer, „keins“, unbekanntes Handle und falsche Art ab.
  - Summary: Das Modell sagt bei jedem neuen Eintrag, ob es ihn schon gibt.
    So wird auch dieselbe Lampe unter anderem Namen erkannt.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.4. Im ersten Testspiel waren alle
    Umleitungen richtig (`TASK-104`).

- `TASK-105` **Fester Steckbrief: eigene Felder für Figuren**
  - Uid: 19f4cceb-1650-4b6f-b52f-efe00ca91e2c.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-25.
  - Priority: Normal.
  - Dependencies: `TASK-101`, `TASK-104`.
  - Goal: Eine Figur trennt feste Angaben (z. B. Alter, Geschlecht, Aussehen,
    Herkunft), langsam veränderliche Charakterzüge und momentane Zustände.
    Charaktereigenschaften werden in Worten beschrieben, nicht in Zahlen.
  - Completion criteria: 1. Die Felder sind mit dem Owner festgelegt und in
    Domäne, Datenbank und API vorhanden.
    2. Kein Zug kann eine ausgefüllte Angabe ändern; ein leeres Feld darf er
    einmal füllen; ein Test prüft das.
    3. Erzählung, Extraktion und Szenenbild nutzen die Felder.
    4. Die Welt-Ansicht zeigt sie, und der Nutzer kann feste Angaben ändern.
    5. Techdocs und Interface-Docs sind aktualisiert.
  - Summary: Alter, Geschlecht, Aussehen und Herkunft einer Figur stehen
    fest. Sie halten Erzählung und Bilder gleichmäßig.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend und Frontend 0.7.0. Eine Altersvorgabe
    für alle Genres bleibt in `TASK-080` offen.

- `TASK-106` **Steckbrief beim Spielstart und für neue Figuren füllen**
  - Uid: ab4e3247-9927-4e29-96c3-f7150afaf667.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-25.
  - Priority: Normal.
  - Dependencies: `TASK-105`.
  - Goal: Der Nutzer legt den Steckbrief seiner Figur beim Spielstart fest.
    Für andere Figuren schlägt das Modell ihn vor, und der Nutzer ergänzt und
    bestätigt. Alle Angaben sind freiwillig; Leeres kann im Lauf des Spiels
    gesetzt werden.
  - Completion criteria: 1. Der Startdialog erfasst den Steckbrief der
    Spielerfigur.
    2. Vorschläge für andere Figuren lassen sich vor der Bestätigung ändern.
    3. Eine neue Figur im Zug erhält beim Anlegen, was die Erzählung nennt.
    Leeres füllt später ein Zug oder der Nutzer; Ausgefülltes ändert kein Zug.
    4. Die nötige Änderung von `llm-integration` §6a und §6b ist vor der
    Umsetzung vom Owner freigegeben.
    5. Tests und Techdocs sind aktualisiert.
  - Summary: Du legst deine Figur fest, für die anderen macht das Modell
    einen Vorschlag, den du anpassen kannst.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend und Frontend 0.7.0. Wie gut das Modell
    den Steckbrief füllt, zeigt das zweite Testspiel (`TASK-104`).

- `TASK-109` **Schauplatzwechsel erkennen und Figuren mitnehmen**
  - Uid: b31b6bbf-09bd-461c-bc79-978bd501cd81.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-25.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Verlassen die Figuren einen Ort, stehen danach Schauplatz und
    Aufenthaltsorte auf dem neuen Ort, auch wenn er in diesem Zug erst
    entsteht.
  - Completion criteria: 1. Den Schauplatz nennt der Aufruf für Figuren und
    Orte, der den neuen Ort kennt; das gilt bei 1, 2 und 3 Aufrufen.
    2. Verliert eine Figur oder Kreatur ihren Ort ohne auflösbaren neuen,
    bekommt sie den Hauptschauplatz des Vorschlags, wenn er ein anderer Ort
    ist. Sonst bleibt der alte.
    3. Ein nachgebauter Vorschlag wie in Zug 8 des Testspiels wechselt
    Schauplatz und Aufenthaltsorte; ein Test prüft es.
    4. Die ergänzten Aufenthaltsorte stehen im Log mit eigenem Grund.
    5. Es kommt kein weiterer Modellaufruf dazu.
    6. Interface-Docs und Techdocs sind aktualisiert.
  - Summary: Geht ihr aus dem Haus auf die Straße, weiß das Spiel danach,
    dass ihr auf der Straße seid.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.11. Die Wirkung mit echtem Modell
    zeigt das zweite Testspiel (`TASK-104`).

- `TASK-110` **Nur eigenständige Gegenstände speichern**
  - Uid: 7b0cb19a-24b8-4e6a-b923-c54b23070732.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-25.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Gerüche, Gesten, Teile von Dingen und Kulisse werden im Zug nicht
    mehr als Gegenstand gespeichert.
  - Completion criteria: 1. Das Modell ordnet jeden neuen Gegenstand eines
    Zugs ein: eigenständiges Ding, Teil von etwas, Wirkung, Geste oder
    Kulisse.
    2. Gespeichert wird nur ein eigenständiges Ding. Was auf einen vorhandenen
    Eintrag umgeleitet wird, geht dabei nicht verloren.
    3. Zusammengesetzte Gesten und Körperteile (mit Bindestrich) erkennt die
    feste Wortliste auch ohne das Modell.
    4. Verworfenes steht im Log mit eigenem Grund, das Log-Tool erklärt ihn.
    5. Interface-Docs und Techdocs sind aktualisiert.
  - Summary: Der Duft einer Blume oder die Seiten eines Buchs sind danach
    keine eigenen Gegenstände mehr.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.11. Die Wirkung mit echtem Modell
    zeigt das zweite Testspiel (`TASK-104`).

- `TASK-111` **Zustände nicht doppelt speichern**
  - Uid: bb170f57-314f-4623-9718-dc30a0ccc087.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-25.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Derselbe Zustand steht nur einmal bei einer Figur oder einem Ding.
  - Completion criteria: 1. „X“ und „X (Zusatz)“ gelten beim Ergänzen und
    Beenden als derselbe Zustand; zwei verschiedene Zusätze bleiben
    verschieden.
    2. Das ist ohne Modell getestet.
  - Summary: Ein fester Griff steht nur einmal da und nicht noch einmal mit
    einem Zusatz in Klammern.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.6.11.

- `TASK-125` **Steckbrief: Geschlecht als Auswahl, keine falschen Werte vom Modell**
  - Uid: f7c982a5-a4c1-49e3-8eb1-0efc3b51bebc.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Der Steckbrief enthält nur Brauchbares: Das Geschlecht ist eine
    feste Auswahl, und technische Angaben oder Stimmungen landen nicht mehr
    dauerhaft in den Feldern.
  - Completion criteria: 1. Das Geschlecht ist männlich, weiblich, divers oder
    leer, im Formular und in der Antwort des Modells. Ein Fürwort im Text
    genügt dem Modell weiterhin.
    2. Vorhandene Spiele laden weiter: Ein gespeichertes Geschlecht, das zur
    Auswahl passt, bleibt; alles andere gilt als leer.
    3. Das Alter bleibt Freitext.
    4. Das Modell bekommt keine technische Rolle mehr zu lesen, sondern
    „Spielerfigur“. Schlägt es so eine Angabe als Hintergrund vor, bleibt das
    Feld leer.
    5. „Rolle und Herkunft“ heißt überall „Hintergrund“, „Eigenschaften“
    überall „Charakterzüge“. Der Prompt grenzt Charakterzüge mit
    Gegenbeispielen von Stimmungen ab, in allen Prompt-Sets gleich.
    6. Der Hinweis im Formular sagt, dass die Angaben für die weitere
    Geschichte gelten und nicht überschrieben werden.
    7. Tests, Techdocs und Interface-Docs sind aktualisiert.
  - Summary: Im Steckbrief standen „er“ als Geschlecht und „player“ als
    Herkunft. Danach wählst du das Geschlecht aus einer Liste, und solche
    Werte kommen nicht mehr hinein.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.0 und Frontend 0.7.3. Ob noch
    Stimmungen in den Charakterzügen landen, zeigt das zweite Testspiel
    (`TASK-104`).

- `TASK-124` **Weiter-Knopf: die Geschichte ohne eigene Eingabe fortsetzen**
  - Uid: daf2bebe-3825-4808-9298-eea050c39ce0.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Spieler kann die Geschichte vom aktuellen Stand aus
    weitererzählen lassen, ohne selbst etwas einzugeben. Seine Figur darf
    dabei Kleinigkeiten tun, trifft aber keine Entscheidung.
  - Completion criteria: 1. Neben dem Eingabefeld steht ein einziger
    Knopf, dessen Text sagt, was ein Klick tut: „Weitererzählen“ bei leerem Feld
    (startet einen Zug ohne Eingabe), „Handlung ausführen“ mit Text und „Neu
    erzählen“, wenn ein alter Zug neu erzählt wird. Er ist aus, solange ein Zug
    läuft; Enter bei leerem Feld startet nichts.
    2. Das Modell bekommt statt einer Eingabe eine eigene Anweisung, die in
    den Einstellungen bearbeitbar ist. Sie steht in allen Prompt-Sets
    wortgleich, und der Owner hat den Wortlaut freigegeben.
    3. Der Verlauf zeigt für so einen Zug keine Aussage des Spielers.
    Zusammenfassung, Bildprompt und spätere Züge bekommen keine erfundene
    Eingabe.
    4. Der Zug lässt sich neu erzählen, unverändert oder mit einer eigenen
    Eingabe. Scheitert er, ist der Fehler sichtbar und der Zug wiederholbar.
    5. Vorhandene Spiele laufen weiter, ohne dass die Datenbank geleert wird.
    6. Die nötigen Ergänzungen von `story-turn` Regel 7 und
    `llm-integration` §5 sind vor der Umsetzung vom Owner freigegeben.
    7. Tests, Techdocs und Interface-Docs sind aktualisiert.
  - Summary: Ein Klick auf „Weitererzählen“ lässt die Geschichte weiterlaufen, zum
    Beispiel um eine Antwort abzuwarten oder einem Gespräch zuzusehen.
  - Resolution: Umgesetzt, getestet, vom Owner im Spiel ausprobiert und am
    2026-12-26 als erledigt bestätigt. In `main` seit Backend 0.8.0 und
    Frontend 0.7.1; ein Knopf seit Frontend 0.7.2, gemeinsame Box seit 0.7.4.

- `TASK-126` **Figur bekommt ihren Eigennamen, statt doppelt angelegt zu werden**
  - Uid: 5506beba-bdc5-4ab4-8804-b7fd70d123e1.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Nennt eine Figur, die bisher unter einer Bezeichnung in der Welt
    steht, ihren Namen, bleibt sie dieselbe Figur und heißt danach so. Der
    Nutzer kann Name und Aliase einer Figur selbst ändern.
  - Completion criteria: 1. Nennt ein Zug den Eigennamen einer vorhandenen
    Figur, wird er ihre Bezeichnung und die alte ein Alias. Das geschieht
    höchstens einmal je Figur; jeder weitere Name wird nur Alias.
    2. Was kein Eigenname ist (Fürwort, Beschreibung, Platzhalter), einer
    anderen Figur gehört oder für zwei Figuren zugleich genannt wird, ändert
    nichts und steht im Log.
    3. Namen und Aliase, die ein Zug einer vorhandenen Figur gibt, zählen im
    selben Zug beim Wiedererkennen: Eine neue Figur dieses Namens wird auf die
    vorhandene umgeleitet.
    4. Der Nutzer kann Name und Aliase einer Figur in der Welt-Ansicht ändern.
    Einen Namen vom Nutzer ersetzt kein Zug, und beim Zurückspulen bleiben
    Name und Aliase einer bearbeiteten Figur.
    5. Die Extraktions-Prompts erklären das neue Feld, in allen Prompt-Sets
    gleich.
    6. Vorhandene Spiele laden weiter, ohne Migration.
    7. `story-turn` Regel 4 und `persistence` Regel 3 sind wie freigegeben
    ergänzt; Tests, Techdocs und Interface-Docs sind aktualisiert.
  - Summary: Eine Nebenfigur stand zweimal in der Welt, nachdem sie ihren Namen
    genannt hatte. Jetzt heißt sie danach einfach so, und du kannst Namen auch
    selbst ändern.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.2 und Frontend 0.7.6. Mit echtem
    Modell nicht geprüft; ob es den Eigennamen an der vorhandenen Figur
    nennt, zeigt das nächste Spiel (`TASK-104`).

- `STORY-025` **Audit: Befunde zu Architektur, Modularität und Duplikaten beheben**
  - Uid: bdcac35c-5cbe-4d19-950c-418ecf7d8a37.
  - Type: Story.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Befunde aus dem Audit vom 25.12.2026 sind abgearbeitet: Code
    steht nur einmal da, Bausteine bleiben klein und austauschbar, und die
    Architekturregeln werden dort geprüft, wo sie gelten.
  - Completion criteria: 1. Provider-Adapter und Verlaufsliste gibt es nur
    noch einmal (`TASK-112`, `TASK-123`).
    2. Die Freigabe der Weltänderungen und die Play-Ansicht bestehen aus
    eigenständigen, einzeln getesteten Teilen (`TASK-114`, `TASK-122`).
    3. Zugriff, Verdrahtung und der Zeitpunkt der Zusammenfassung stehen je
    an der Stelle, die die Architektur vorsieht (`TASK-115`, `TASK-116`,
    `TASK-117`).
    4. Die Regeln decken die geregelten Dateien und das Frontend ab und
    werden automatisch geprüft (`TASK-113`, `TASK-121`, `TASK-118`,
    `TASK-119`, `TASK-120`).
    5. Das Verhalten der Anwendung ist unverändert, außer der zusätzlichen
    Zugriffsprüfung (`TASK-115`), dem Log bei Bildprompts (`TASK-112`) und der
    Zusammenfassung (`TASK-117`); alle Tests einschließlich PostgreSQL sind
    grün.
    6. Die Messungen aus den Notizen sind wiederholt, und die neuen Werte
    stehen daneben.
  - Summary: Der Aufbau ist im Kern gut. Diese Story räumt die Stellen auf, an
    denen Code kopiert, zu groß geworden oder nicht durch Regeln geschützt
    ist.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3 und Frontend 0.7.7. Kleine Funde
    ohne eigenen Task stehen in den Notizen.

- `TASK-112` **Provider-Adapter zu einem Satz für alle Anbieter zusammenlegen**
  - Uid: e559c98a-e81b-40b9-8f09-f3298e07640a.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Für jede der fünf Textaufgaben (Erzählen, Spielstart,
    Start-Extraktion, Zug-Extraktion, Zusammenfassung) gibt es genau eine
    Adapterklasse, die mit Provider-ID und Anzeigename für LM Studio, Groq und
    Gemini gebaut wird.
  - Completion criteria: 1. Statt 15 Adapterklassen gibt es fünf; ein weiterer
    OpenAI-kompatibler Anbieter braucht keine neue Adapterklasse.
    2. Fehlerarten, Fehlermeldungen und Log-Einträge (`llm.response_invalid`)
    sind je Anbieter unverändert.
    3. Die Adaptertests stehen einmal da und laufen für jeden Anbieter.
    4. In `api/app.py` entstehen die Adapter aller Aufgaben aus einer
    gemeinsamen Anbieterliste.
    5. Interface-Docs, Katalog und Techdocs nennen die neuen Klassen.
    6. Ein Anbieter oder ein einzelnes Modell kann ein eigenes Format für
    Anfrage und Antwort bekommen, ohne dass sich für die anderen etwas ändert;
    ein Test zeigt beides an einem Beispiel.
  - Summary: Derselbe Code steht dreimal da, einmal je Modell-Anbieter. Danach
    gibt es ihn einmal, und ein neuer Anbieter ist schnell ergänzt.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3. Mit echten Anbietern nicht
    gelaufen.

- `TASK-113` **Scope-Pfade an die Dateien anpassen, die sie regeln**
  - Uid: c0d1947f-9d91-446d-833b-5ba83b43c001.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Wer eine Datei ändert, für die ein Scope Regeln enthält, bekommt
    diesen Scope vor der Änderung verlangt.
  - Completion criteria: 1. Die Zuordnung der Dateien zu `story-turn` und
    `llm-integration` ist vom Owner freigegeben.
    2. Die Scopes-Tabelle in `architecture.md` erfasst alle zugeordneten
    Dateien, auch künftige Regeln der Weltfreigabe.
    3. Der Pfadabgleich des Harness (`match_path`) bestätigt das für jede
    Datei der Liste, und der Sitzungsstart meldet keinen Tabellenfehler.
    4. Die Tabelle bleibt gepflegt: Eine vom Owner freigegebene Regel verlangt,
    dass jede neue, verschobene oder umbenannte Datei in derselben Änderung
    zugeordnet wird, und ein Architekturtest schlägt fehl, wenn eine Datei
    fehlt oder ein Eintrag ins Leere zeigt.
  - Summary: Die Regeln für die Weltfreigabe werden ausgerechnet bei der Datei
    nicht verlangt, die am häufigsten geändert wird. Das wird geschlossen.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-114` **Freigabe der Weltänderungen in eigene Schritte teilen**
  - Uid: 0e9970be-329b-404a-9751-ec1cb6220487.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `TASK-113`.
  - Goal: `ApproveWorldChanges` zeigt nur noch den Ablauf der Freigabe; Bauen,
    Gruppieren, Anwenden und Berichten sind eigene, einzeln getestete
    Schritte.
  - Completion criteria: 1. Charakterisierungstests halten das heutige
    Verhalten fest und sind vor dem Umbau grün.
    2. `ApproveWorldChanges.apply` hat unverändert Anfrage und Ergebnis; die
    bestehenden Freigabetests laufen ohne inhaltliche Änderung grün.
    3. Bauen der Operationen, Bilden der Einheiten, Anwenden mit
    Konfliktlösung und Berichten sind eigene Leaves mit eigenen Tests ohne
    Modell.
    4. Eine neue Freigaberegel besteht aus einem eigenen Leaf und genau einer
    Stelle im Ablauf; das ist in den Notizen an einer vorhandenen Regel
    gezeigt.
    5. `story-turn` Regel 4 gilt inhaltlich unverändert; Katalog und
    Interface-Docs sind aktualisiert.
    6. Jeder Schritt und jede Einzelregel wird übergeben und ist austauschbar;
    jede der neun Aufräumregeln aus der Spec lässt sich in der Verdrahtung
    weglassen, und ein Test zeigt je Regel, dass die Freigabe ohne sie eine
    gültige Welt liefert. Im Spiel sind alle Regeln aktiv.
  - Summary: Die Datei, die Änderungen an der Welt prüft, wächst mit jeder
    Regel und wird unübersichtlich. Sie wird in klare Schritte geteilt, das
    Verhalten bleibt gleich.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-115` **Zugriffsprüfung in die Operationen holen und nur einmal bauen**
  - Uid: 4d179b60-f71b-4f93-b471-48af1091f9e2.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Jede Operation, die ein Spiel im Auftrag eines Nutzers liest oder
    ändert, prüft selbst, ob er Mitglied ist, und diese Prüfung steht nur an
    einer Stelle im Code.
  - Completion criteria: 1. `UpdateGameConfiguration` und `EditRunCharacter`
    erhalten die Identität des Aufrufers und lehnen Nichtmitglieder mit
    `RunAccessDenied` ab; je ein Test prüft das ohne Router.
    2. Die Mitgliedsprüfung gibt es einmal; `LoadGame`, `LoadPlayerInput`,
    `SubmitStoryTurn`, `ReplayStoryInput` und `RewindStoryToInput` benutzen
    sie.
    3. Der Endpunkt zum Ändern einer Figur lädt das Spiel nicht mehr allein
    für die Prüfung.
    4. Statuscodes und Fehlercodes der API sind unverändert.
    5. Interface-Docs und Katalog sind aktualisiert.
    6. Die vom Owner freigegebene Regel „Access to a run“ steht in
    `architecture.md`.
  - Summary: Ob jemand ein Spiel ändern darf, prüft bei zwei Funktionen nur
    die äußere Schicht. Künftig prüft es die Funktion selbst, überall auf
    dieselbe Weise.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-116` **Bausteine nur noch in der Verdrahtung erzeugen**
  - Uid: 12e3a6da-8acf-4721-a791-bbe1739f76e8.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Welche Bausteine eine Operation benutzt, steht an einer sichtbaren
    Stelle in der Verdrahtung; keine Operation erzeugt sich ihre Bausteine
    selbst.
  - Completion criteria: 1. `ExtractStoryTurnChanges` bekommt
    `MergeExtractionParts` übergeben und erzeugt es nicht mehr in `apply`.
    2. Keine Operation erzeugt eine andere Operation im Konstruktor, als
    Standardwert oder in `apply`; Standardzusammenstellungen stehen in
    benannten Builder-Funktionen.
    3. In `api/app.py` hat jede Zusammenstellung ihren eigenen Builder, und
    jeder Speicher wird nur einmal erzeugt.
    4. Verhalten unverändert, alle Tests grün.
  - Summary: An einigen Stellen holen sich Bausteine ihre Teile selbst. Danach
    sieht man an einer Stelle, was womit zusammengebaut ist, und kann es dort
    austauschen.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-117` **Zeitpunkt der Zusammenfassung als eigene Policy**
  - Uid: fd973340-8ef1-49ba-8f9e-85d7ee01f546.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ob nach einem Zug zusammengefasst wird und welche Züge dazugehören,
    entscheidet eine eigene, austauschbare Policy; `PlayStoryTurn` führt nur
    aus. Das Intervall ist in den Einstellungen änderbar, eine gescheiterte
    Zusammenfassung hält das Spiel nicht mehr auf, und die Zusammenfassung ist
    Prosa.
  - Completion criteria: 1. Eine typisierte Policy entscheidet über Fälligkeit
    und Fenster und ist ohne Modell getestet, auch an den Grenzen (erster Zug,
    kurze Geschichte, nach dem Neu-Erzählen).
    2. `PlayStoryTurn` rechnet weder Intervall noch Fenster aus und behandelt
    die Policy wie `WorldTrackingPolicy`.
    3. Ein neuer Absatz schließt immer an den letzten an: Nach einer
    gescheiterten Zusammenfassung und nach einer Änderung des Intervalls laufen
    die folgenden Züge weiter, und Fehlendes wird nachgeholt. Je ein Test
    zeigt das, auch mit PostgreSQL. Bei festem Intervall ohne Fehler entstehen
    dieselben Absätze wie bisher.
    4. In den Einstellungen unter „Spiel“ lässt sich „Zusammenfassung alle N
    Züge“ (1 bis 20) ändern; es gilt für alle Spiele ab dem nächsten Zug. Bis
    etwas gespeichert ist, gilt `app.toml`.
    5. Der Zusammenfassungs-Prompt verlangt im Standard und in allen
    Prompt-Sätzen Prosa ohne Listen, Überschriften und Markdown und beschreibt
    den heutigen Ablauf (neuer Absatz statt Fortschreiben).
    6. Katalog, Interface-Docs und Techdocs sind aktualisiert.
  - Summary: Du stellst selbst ein, alle wie viele Züge zusammengefasst wird,
    die Zusammenfassung liest sich als Text, und ein Fehler dabei hält das
    Spiel nicht mehr auf.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3 und Frontend 0.7.7. Vorhandene
    Datenbanken behalten den alten Zusammenfassungs-Prompt, bis die Aufgabe
    zurückgesetzt wird.

- `TASK-118` **Architekturtests auf die Bauregeln ausweiten**
  - Uid: fb2078ca-bd7f-432a-b35b-c28031e48e2f.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `TASK-116`.
  - Goal: Verstöße gegen die Bauregeln für Operationen fallen im Testlauf auf,
    nicht erst beim nächsten Audit.
  - Completion criteria: 1. Ein Test prüft für jede Operation der
    Anwendungsschicht: `apply` mit genau einer typisierten Anfrage und dem
    Ergebnis `Success` oder `Success | Failure`.
    2. Ein Test verbietet, dass eine Operation eine andere erzeugt.
    3. Ein Test verbietet Importe von der Infrastruktur zur API, und die
    Importprüfung erkennt auch relative Importe über Schichtgrenzen.
    4. Jeder neue Test ist an einem absichtlichen Verstoß geprüft.
    5. Die Regeln in `architecture.md` nennen ihre Tests (`Enforced by`); der
    Owner hat das freigegeben.
  - Summary: Bisher wird automatisch nur geprüft, welche Schicht welche
    benutzt. Künftig wird auch geprüft, ob die Bausteine richtig gebaut sind.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-119` **Typprüfung für das Backend einrichten**
  - Uid: 8d8db020-4734-4bf1-889d-ab032f01cb5e.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `TASK-114`.
  - Goal: Die Typangaben im Backend werden von einem Werkzeug geprüft und
    stimmen.
  - Completion criteria: 1. Werkzeug und Strenge sind mit dem Owner
    entschieden und in `Backend/pyproject.toml` eingetragen.
    2. Der Lauf über `Backend/src/story_game` ist fehlerfrei; jede Ausnahme
    ist im Code begründet.
    3. Der Befehl steht in der technischen Dokumentation.
    4. Echte Fehler, die dabei auffallen, sind mit Test behoben; sonst bleibt
    das Verhalten unverändert.
  - Summary: Der Code gibt überall Datentypen an, aber niemand prüft sie. Ein
    Werkzeug findet solche Fehler künftig vor dem Start.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Backend 0.9.3.

- `TASK-120` **Automatische Prüfung bei jedem Push einrichten**
  - Uid: 9ff92467-c3dc-4bea-ac3b-e6691038eb30.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Jeder Push auf GitHub wird automatisch geprüft, und ein Fehler ist
    vor dem Zusammenführen sichtbar.
  - Completion criteria: 1. Der Owner hat entschieden, ob und wo die Prüfung
    läuft (z. B. GitHub Actions) und bei welchen Branches.
    2. Geprüft werden die Backend-Tests einschließlich PostgreSQL sowie
    Typprüfung, Lint und Tests des Frontends.
    3. Persistenztests werden dort nicht still übersprungen; Live-Tests gegen
    Modelle oder Modal laufen nicht mit.
    4. Ein absichtlich roter Testlauf wird als Fehler gemeldet.
    5. Die technische Dokumentation beschreibt den Ablauf.
  - Summary: Heute laufen Tests nur, wenn jemand sie startet. Künftig prüft
    GitHub jede Änderung von selbst.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit 2026-12-26.

- `TASK-121` **Architekturregeln für das Frontend festlegen**
  - Uid: 8d01400e-ca7f-4e7e-b522-20a0ae127069.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Für `Frontend-Web` gibt es verbindliche Architekturregeln, die vor
    Änderungen gelesen werden müssen.
  - Completion criteria: 1. Mit dem Owner geklärt sind mindestens: Aufteilung
    der Ordner, was eine Komponente und was ein Hook tut, wo Serverdaten und
    Regeln liegen, wann etwas in den Katalog der Bausteine kommt.
    2. Entschieden ist, ob das Frontend selbst entscheiden darf, wann etwas
    passiert (heute: automatische Szenenbilder).
    3. Ein vom Owner freigegebener Scope für `Frontend-Web/src/**` steht in
    der Scopes-Tabelle.
    4. Bestehende Abweichungen sind aufgelistet. Die Abweichung in der
    Importrichtung ist behoben; größere haben, wenn sie behoben werden sollen,
    einen eigenen Task.
  - Summary: Die Architekturregeln gelten bisher nur für das Backend. Das
    Frontend bekommt eigene, damit auch dort klein und wiederverwendbar gebaut
    wird.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Frontend 0.7.7. Bestehende Abweichungen sind in
    den Notizen aufgelistet, ohne eigenen Task.

- `TASK-122` **Play-Ansicht in eigenständige Teile zerlegen**
  - Uid: 7d2423aa-60ea-48c0-a6f6-9d11793fc941.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `TASK-121`.
  - Goal: `Play.tsx` setzt die Ansicht nur noch zusammen; die einzelnen
    Aufgaben stecken in eigenen Hooks und Komponenten.
  - Completion criteria: 1. Der laufende Zug, „Ab hier neu erzählen“, Eingabe
    mit Vorschlägen, Lesefenster mit Scrollposition und Seitennavigation sind
    eigene Teile mit eigenen Tests.
    2. Der Navigationseintrag und das Merken einer Einstellung im Browser sind
    je einmal gebaut.
    3. Bedienung und Aussehen sind unverändert; die bestehenden Tests in
    `Play.test.tsx` laufen ohne inhaltliche Änderung grün.
    4. Der Frontend-Katalog nennt die wiederverwendbaren Teile.
  - Summary: Der Spielbildschirm steckt fast komplett in einer Datei.
    Aufgeteilt lassen sich Teile einzeln ändern, ohne den Rest zu gefährden.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Frontend 0.7.7.

- `TASK-123` **Verlaufsliste in den Einstellungen nur einmal bauen**
  - Uid: acc3835e-443c-456b-b9d0-14a591bcfd64.
  - Type: Task.
  - Parent: `STORY-025`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Prompts, Modelle und Bildeinstellungen zeigen ihren Verlauf mit
    derselben Komponente.
  - Completion criteria: 1. Eine gemeinsame Komponente zeigt Ladezustand,
    Fehler und Versionen; die drei Stellen geben nur Daten und die Zeile je
    Version hinein.
    2. Aussehen und Texte sind unverändert; die Quelle der Version erscheint
    weiterhin nur dort, wo es sie gibt.
    3. Die Komponente ist getestet und steht im Frontend-Katalog.
  - Summary: Die Liste früherer Versionen wurde dreimal fast gleich gebaut.
    Danach gibt es sie einmal.
  - Resolution: Umgesetzt, getestet und vom Owner am 2026-12-26 als erledigt
    bestätigt. In `main` seit Frontend 0.7.7.

- `TASK-052` **Cloud-Test des Harness (Testeintrag, darf beendet werden)**
  - Uid: e330a499-4821-49c5-bd52-3da5bd62f039.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-22.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Der Eintrag dient als Nachweis, dass ein in der Cloud angelegter
    Backlog-Eintrag nach dem Zusammenführen im ToDo-Viewer ankommt.
  - Completion criteria: 1. Der Eintrag erscheint nach Pull und Sync im
    ToDo-Viewer mit Label und Uid. 2. Der Eintrag darf danach beendet
    werden.
  - Summary: Testeintrag aus einer Cloud-Sitzung, um den Weg von der Cloud
    in den ToDo-Viewer zu belegen. Er hat keinen fachlichen Inhalt.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Der Eintrag ist mit
    Label und Uid im Backlog angekommen und hat seinen Zweck erfüllt.

- `EPIC-001` **Storygame-Datenmodell neu implementieren**
  - Uid: 90dc3881-f82f-4c37-bf75-b463bee1a88a.
  - Type: Epic.
  - Status: Completed.
  - Created: 2026-08-04.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Das beschlossene Datenmodell für ein Storygame in einer Onion
    Architecture umsetzen. Die Umsetzung erfolgt schrittweise: zuerst
    fachliche Domain-Entities, danach Datenbankanbindung und anschließend
    die produktive API.
  - Completion criteria: Die zentralen Storygame-Daten können über fachliche
    Domain-Entities modelliert, anschließend dauerhaft gespeichert und
    schließlich über eine API erstellt, gelesen und verändert werden.
    Kanonische Zustandsänderungen werden ausschließlich über geprüfte
    Anwendungslogik übernommen; das LLM erhält keinen direkten
    Schreibzugriff auf den GameState.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Domäne, Persistenz
    und API sind umgesetzt, alle Kinder abgeschlossen; Änderungen am Zustand
    laufen nur über die Freigabe.

- `TASK-042` **Unbekannte Referenzen im Turn-Approval sauber behandeln (Übergangslösung ersetzen)**
  - Uid: 6b95f867-3117-4f9d-a0a0-6815abfedfcf.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-10-04.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Der Turn-Approval geht mit erfundenen oder falsch geschriebenen
    Handles/Referenzen des Modells auf eine bewusste, dokumentierte Weise
    um, ohne dass ein einzelner Fehler den ganzen Zug verwirft und ohne dass
    Änderungen still verschwinden.
  - Completion criteria: 1. Die Übergangslösung
    (`ApproveStoryTurnChanges._each`, Event `ProposalItemDropped`) ist durch
    eine saubere Lösung ersetzt, z. B. Reparaturversuch mit Fehlermeldung
    und gültigen Handles, geschärfter Prompt und/oder Label-Fallback bei
    eindeutigem Treffer. 2. Das Verhalten ist in `llm-integration.md` §6
    festgehalten (Retry-/Teilfehler-Verhalten explizit, Architekturregel
    'Retrying ... MUST be explicit'). 3. Tests decken Wiederherstellung und
    endgültiges Scheitern ab.
  - Summary: Aktuell wird bei einer unbekannten Referenz nur das betroffene
    Element des Zugs verworfen (Warnung im Log), damit schwächere Modelle
    nicht ständig den ganzen Zug verlieren. Das ist nur eine Notlösung und
    muss sauber umgebaut werden.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Durch andere Tasks
    umgesetzt: Einträge werden einzeln verworfen und protokolliert
    (`TASK-091`), Bekanntes wird umgeleitet (`TASK-098`, `TASK-100`), die
    Freigabe hat eigene Schritte (`TASK-114`). Das Verhalten steht in
    `llm-integration` §6 und `story-turn` Regel 4. Einen Reparaturversuch
    beim Modell gibt es nicht.

- `TASK-028` **Repetition-Loop und Entitäts-Relevanz bei der Initial-Extraction beheben**
  - Uid: 57390a71-da8f-40d6-a3f1-700698f84a18.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-08-18.
  - Priority: Important.
  - Dependencies: `STORY-009`, `TASK-009`, `TASK-012`.
  - Goal: Der Live-Test `test_state_extract` schlägt reproduzierbar fehl,
    weil das Extraction-Modell (`llama@q4_k_m`, Temperature 0.1, striktes
    JSON-Schema) in eine Wiederholungsschleife läuft und dieselbe Handvoll
    Entitäten wiederholt ausgibt, bis das Kontextlimit erreicht und die
    Antwort abgeschnitten wird. Unabhängig davon fragmentiert der Prompt
    Objekte zu grob in Teil-Entitäten (z. B. "Griff des Schwertes" statt
    "Schwert") und extrahiert auch narrativ irrelevante, transiente
    Requisiten (z. B. ein Buttermesser beim Brotschmieren), während
    plotrelevante Gegenstände (ein Schwert, ein Messer als Waffe) korrekt
    als Entität geführt werden sollen. `TASK-012` hat Temperatur 0.1 ohne
    Tokenlimit bewusst bestätigt; diese Entscheidung muss im Licht des
    Repetition-Loops erneut geprüft werden, nicht stillschweigend
    überschrieben werden.
  - Completion criteria: Entschieden und umgesetzt ist, wie die
    Wiederholungs- schleife verhindert wird (z. B. Sampling-Anpassung,
    Modellwahl oder eine neue Generation-Option) und wie der Prompt Objekte
    nach narrativer Relevanz statt nach bloßer Erwähnung extrahiert, ohne
    plotrelevante Gegenstände wie Waffen zu verlieren. Der Live-Test
    `test_state_extract` läuft wiederholt ohne Abschneiden durch; der
    resultierende WorldState enthält keine künstlich fragmentierten
    Teil-Entitäten und keine transienten Requisiten ohne erwartbare
    Wiederverwendung. Jede Sampling- oder Modelländerung ist mit Begründung
    dokumentiert und gegen die in `TASK-012` bestätigte Entscheidung
    abgeglichen.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Die Relevanz regelt
    der Filter aus `TASK-092`, auch bei der Initial-Extraktion. Die
    Wiederholungsschleife betraf `llama@q4_k_m`; dieses Modell ist nicht mehr
    eingestellt. `test_state_extract` wurde nicht erneut live ausgeführt.

- `TASK-079` **Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen**
  - Uid: 81110d37-0026-4665-9359-33631f20add3.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Sammelstelle für Wünsche, Beobachtungen und Probleme rund um den
    WorldState (Weltwissen), bis die Planung der Überarbeitung beginnt. Aus
    der Sammlung entstehen später eine Planung und konkrete Stories oder
    Tasks; dieser Eintrag setzt selbst nichts um.
  - Completion criteria: 1. Die gesammelten Wünsche sind gesichtet und
    gruppiert.
    2. Die Planung der Überarbeitung ist mit dem Owner abgestimmt.
    3. Aus der Planung sind Stories oder Tasks angelegt (oder der Eintrag
    ist einer Story zugeordnet), und dieser Eintrag ist abgelöst.
  - Summary: Hier werden Wünsche für den WorldState gesammelt, zum Beispiel
    dass altes Anfangswissen im Spiel liegen bleibt, obwohl es nicht mehr
    relevant ist. Geplant und umgesetzt wird erst danach.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Die gesammelten
    Wünsche stehen in eigenen Items: `STORY-022`, `STORY-024` und
    `TASK-049`.

- `TASK-083` **Extraktion zuverlässiger machen: Befunde sammeln und Lösung planen**
  - Uid: a2e82c95-6417-401e-b50c-af37b8639d42.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Sammelstelle für Befunde (Indizien aus Logs, Messungen, Tests)
    dazu, warum die Zug-Extraktion scheitert oder zu groß wird, bis ein
    klares Bild entsteht. Daraus entsteht eine abgestimmte Planung mit
    konkreten Stories oder Tasks (z. B. Aufgabe konkreter stellen,
    Weltausschnitt zuschneiden, Belege anpassen, Aufteilen nach `TASK-055`).
    Der Denkmodus bleibt an, und ein größerer Kontext gilt nicht als Lösung.
    Dieser Eintrag setzt selbst nichts um.
  - Completion criteria: 1. Die Befunde sind mit Datum und Quelle (Log,
    `call_id`, Messung) in den Notes gesammelt, ohne Story-Text.
    2. Die Ursachen sind bewertet und mit dem Owner abgestimmt.
    3. Aus der Planung sind Stories oder Tasks angelegt, und dieser Eintrag
    ist abgelöst.
  - Summary: Sammel-Task für Indizien zur scheiternden oder zu großen
    Zug-Extraktion; erster Befund: das Modell denkt sich bis an die
    Token-Grenze und kommt nicht zur Antwort.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Die Befunde sind in
    `STORY-024` und `STORY-022` überführt. Die offenen Fragen zum langen
    Denken entfallen, weil das heutige Extraktionsmodell ohne Denken läuft.

- `TASK-055` **Spezialisierte WorldState-Extraktion (mehrere fokussierte Aufrufe) prüfen**
  - Uid: 8f7aebfc-daed-4ffb-b93e-a2da998601b1.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-11-25.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Die Extraktion eines Zugs kann statt eines gemeinsamen
    Modellaufrufs mehrere fokussierte Aufrufe je Bereich ausführen (Figuren,
    Gegenstände, Orte und Beziehungen, Fakten und Wissen, Ziele), um
    schwächere bzw. lokale Modelle zuverlässiger zu machen. Die
    Teilergebnisse werden zu demselben gemeinsamen Änderungsvorschlag
    zusammengeführt; Prüfung, Freigabe und atomares Speichern bleiben
    unverändert.
  - Completion criteria: 1. Entschieden ist, ob und für welche Modelle bzw.
    Tasks die spezialisierte Extraktion genutzt wird (gegen die gemeinsame
    Extraktion abgewogen: Qualität, Kosten, Laufzeit).
    2. Bei Umsetzung: je Bereich ein eigener Request mit eigenem
    Systemprompt; ein sichtbarer Aggregationsschritt löst Duplikate und
    Querverweise zwischen den Teilergebnissen auf.
    3. Fehlgeschlagene Bereiche können einzeln wiederholt werden; ein Zug
    wird nie mit teilweise extrahierten Änderungen gespeichert.
    4. Validierung, Freigabe und Persistenz werden nicht doppelt
    implementiert; der allgemeine LLM-Vertrag bleibt unverändert.
  - Summary: Perspektivische Option aus dem früheren LLM-Plan: die
    Extraktion auf mehrere kleine Aufrufe je Bereich aufteilen statt eines
    großen.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Drei Aufrufe bleiben
    Standard (`[extraction] parts = 3`). In `main` und in ganzen Spielen
    gelaufen; ein Vergleich mit der gemeinsamen Extraktion wurde nicht
    gemessen.

- `TASK-092` **Zweck von Fakten festlegen und Extraktions-Prompt schärfen**
  - Uid: 1855070c-f8be-410f-8d26-bff7782d564d.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Extraktion nimmt nur noch Fakten auf, die über die aktuelle
    Szene hinaus gelten und spätere Handlung beeinflussen können.
    Handlungen, Gesprochenes, Stimmungen und die momentane Lage werden nicht
    mehr als Fakten abgelegt.
  - Completion criteria: 1. Der Zweck von Fakten ist im Domänenmodell
    (Interface-Doku) beschrieben.
    2. Der Extraktions-Prompt (Initial und Zug, alle Prompt-Sätze) enthält
    die Definition, eine Ausschlussliste und Beispiele.
    3. Das Vergleichs-Tool zeigt für dieselben Züge weniger Fakten je Zug
    als vorher, ohne dass dauerhafte Fakten wie das Alter einer Figur
    fehlen; das Ergebnis ist in den Notizen festgehalten.
  - Summary: Die KI soll nur noch wichtige, dauerhafte Fakten speichern,
    nicht jede Handlung und jeden Satz.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Zweck und Prompts
    sind umgesetzt. Der Vorher/Nachher-Vergleich aus Kriterium 3 entfällt:
    `TASK-095`, `TASK-101`, `TASK-102` und `TASK-110` haben die Extraktion
    seither geändert; die Wirkung zeigt das Testspiel (`TASK-104`).

- `STORY-018` **Bildmodell, LoRAs und Bildprompt vom Admin steuern**
  - Uid: 5274fbbf-f1c9-4009-9998-5e55d28c1e04.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-17.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ein Admin legt in den Einstellungen fest, mit welchem Bildmodell,
    welchen LoRAs und ob mit Refine (und welchem Modell) Szenenbilder
    entstehen. Der Bildprompt wird je Modell-Stil (kurze Begriffe oder
    ausführliche Sätze) geschrieben und vom Admin über Zusatz-Prompt,
    Einschränkungen und einen Bildstil je Genre beeinflusst. Spieler wählen
    nichts mehr. Die Bausteine sind lose gekoppelt: Modelle unterscheiden sich
    in Daten, der Ablauf ist ein Composite hinter dem unveränderten Aufruf.
  - Completion criteria: 1. Modelle und Bild-LoRAs liegen in der Datenbank und
    werden vom Admin aus einer lokalen, nicht eingecheckten TOML-Datei
    importiert; Modal wird dafür nicht abgefragt.
    2. Der Admin wählt Bildmodell, bis zu `max_loras` LoRAs mit Gewicht,
    Refine (an/aus, Modell, Stärke) und optionale Negativ-Prompts;
    Auswahlregeln (Art, Modellzuordnung, Gewichtsgrenzen) werden serverseitig
    erzwungen, jede Änderung ist versioniert.
    3. Das Bild wird nach dem Prompt-Stil des Modells geschrieben (TAGS oder
    SENTENCES), Trigger-Wörter der LoRAs stehen im Prompt, die LoRAs gehen als
    `loras: [{file, weight}]` an Modal.
    4. Admin-Zusatz-Prompt (`image_additions`), Einschränkungen
    (`image_restrictions`) und der Bildstil des Genres erreichen die LLM, die
    den Bildprompt schreibt, und sind in den Prompt-Einstellungen versioniert
    editierbar.
    5. Spieler können weder Modell noch LoRAs noch Refine wählen; die API und
    das Frontend bieten das nicht mehr an.
    6. `GenerateSceneImage` ist ein Composite mit Leaves; Tests belegen
    Reihenfolge, Verzweigung und Fehlerverhalten; Architekturtests grün.
    7. Technische Doku, Interface-Kataloge und Tagesbericht sind aktuell; die
    Katalogdatei steht in `.gitignore`.
  - Summary: Der Admin steuert Bildmodell, LoRAs, Refine, Zusatz-Prompt und
    Bildstil je Genre; der Katalog kommt aus einer lokalen Datei in die
    Datenbank, der Bildablauf wird zu einem lose gekoppelten Composite.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. `TASK-064` bis
    `TASK-070` sind umgesetzt. Die späteren Erweiterungen `TASK-071` und
    `TASK-072` gehören jetzt zu `STORY-012`.

- `TASK-078` **Ablauf je Zug loggen und Auswertung erweitern**
  - Uid: e757c08c-d86e-44e3-adcf-a8cc2e0c3ff1.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: `TASK-076`, `TASK-077`.
  - Goal: Jeder Zug (und die Initialisierung) hinterlässt je Schritt eine
    Zeile mit Dauer und Ergebnis sowie Weltkennzahlen; das Auswertungsskript
    fasst Ablehnungscodes, Ref-Formen und Zug-Ergebnisse zusammen.
  - Completion criteria: 1. Schrittzeilen für Kontextauswahl, Erzählung,
    Extraktion, Freigabe, Zusammenfassung und Commit (Test).
    2. `tools/llm_log_report` wertet die neuen Zeilen aus (Test mit
    Beispiel-Log).
    3. `docs/techdocs/operations/logging.md` ist aktualisiert.
  - Summary: Ein Bericht zeigt auf einen Blick, wie viele Züge scheitern und
    woran.
  - Resolution: Vom Owner am 2026-12-26 abgelehnt: Der Log-Viewer
    (`STORY-021`) zeigt Ablauf, Ergebnis und Ablehnungen je Zug. Nicht
    umgesetzt bleiben die Dauer der Schritte ohne Modellaufruf und die
    Auswertung der Ablehnungen in `tools/llm_log_report`.

- `STORY-019` **Extraktionsfehler im Debug-Modus gezielt auswerten**
  - Uid: a99b514f-9c9d-4ea5-86b0-bfff5756bc9b.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Im Logmodus `debug` entstehen zwei Dateien: eine harmlose
    Analysedatei ohne jeden Prompt-, Story- oder Modelltext und eine
    Inhaltsdatei, die nur über IDs an der ersten hängt. Allein mit der
    Analysedatei lässt sich jeder Fehler eines Zugs einem Zug, einem
    Modellaufruf und einem Vorschlags-Item zuordnen und nach Ursache zählen,
    damit Prompt, Schema und Freigabe gezielt nachgeschärft werden können.
  - Completion criteria: 1. Die Analysedatei enthält keinen Prompt-, Story-
    oder Modelltext und keine Namen; ein Wächtertest prüft das.
    2. Jede Ablehnung nennt einen stabilen Code, das betroffene Item und die
    Typen von Quelle und Ziel.
    3. Jeder Eintrag der Inhaltsdatei ist über `content_id` aus der
    Analysedatei auffindbar; alle Zeilen eines Zugs tragen `run_id`,
    `input_id` und je Modellaufruf eine `call_id`.
    4. Der Log-Viewer (`tools/content_log_web.py`, `STORY-021`) zeigt je Zug
    das Ergebnis und die verworfenen Einträge mit Ablehnungscode, Ursache und
    den Arten von Quelle und Ziel.
    5. Das prod-Log enthält keine Story-Inhalte mehr (z. B. Ref-Werte).
    6. Technikdoku `docs/techdocs/operations/logging.md` beschreibt beide
    Dateien und ihre Felder.
  - Summary: Damit wir sehen, warum die Welt-Extraktion so oft scheitert,
    schreibt der Debug-Modus ein ausführliches, aber textfreies
    Analyse-Log plus eine getrennte Datei mit Prompts und Antworten.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Umgesetzt mit
    `TASK-074` bis `TASK-077`, `TASK-082` und `TASK-084`; die Auswertung
    leistet der Log-Viewer (`STORY-021`), `TASK-078` ist abgelehnt.

- `TASK-097` **Vergleichs-Tool: Dubletten, neue Entitäten und neue Fakten je Zug zählen**
  - Uid: fa3b8dd1-b6ce-4b0c-954d-d9cf418a6ed2.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-12-24.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Das Vergleichs-Tool zeigt je Zug und Variante, wie viele Entitäten
    und Fakten neu entstehen und wie viele davon Dubletten sind, damit jede
    weitere Änderung an Zahlen gemessen wird.
  - Completion criteria: 1. Je Lauf stehen textfrei in den Benchmarks: neue
    Entitäten je Art, neue Fakten, Updates, sichere Dubletten (gleicher Name
    oder Alias, gleiche Art) und Verdachtsfälle (gleiches Hauptwort).
    2. Der Report zeigt die Werte je Variante und je Zug.
    3. Der Ausgangswert mit dem heutigen Stand und dem Extraktionsmodell des
    Owners ist in den Notizen der Story festgehalten.
    4. Tests laufen ohne Datenbank und ohne echtes Modell.
  - Summary: Hilft später beim Feinschliff der Prompts, wenn Unterschiede
    klein sind. Für die ersten Schritte reicht ein Testspiel.
  - Resolution: Vom Owner am 2026-12-26 abgelehnt: Die Zählung war für die
    Auswertung der Testspiele nicht nötig.

- `TASK-054` **Ablage der Frontend-Tests klären**
  - Uid: 2bc66fa4-865d-421d-88ab-a384793a406f.
  - Type: Task.
  - Parent: None.
  - Status: Rejected.
  - Created: 2026-11-25.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Es ist entschieden, wo die Tests von `Frontend-Web` (derzeit rund
    30 `*.test.*`-Dateien direkt in `Frontend-Web/src`) und `tools/tests`
    liegen, da die Harness-Config nur einen Testordner (`Backend/tests`)
    kennt.
  - Completion criteria: 1. Die Optionen (z. B. Frontend als Teilprojekt mit
    eigenem Testordner, bewusste Ausnahme für co-lokalisierte Tests, Umzug
    nach `Frontend-Web/tests`) sind mit Vor- und Nachteilen in den Notizen
    festgehalten.
    2. Der Owner hat entschieden; die Entscheidung ist in den Notizen und,
    falls nötig, in Config oder Architekturregeln umgesetzt.
    3. Bei einem Umzug ist dafür ein eigener Umsetzungseintrag angelegt.
  - Summary: Die Frontend-Tests liegen neben dem Quellcode, der Harness
    erwartet einen getrennten Testordner; das muss entschieden werden.
  - Resolution: Vom Owner am 2026-12-26 abgelehnt: doppelt. Die Ablage der
    Frontend-Tests ist Frage 3 in `TASK-127`, `tools/tests` ist dort
    aufgenommen.

- `TASK-018` **Verdecktes Wissen im Story-Prompt kennzeichnen**
  - Uid: 18537bcb-be2d-470b-b2a4-3b4673705d5d.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-08-17.
  - Priority: Prospective.
  - Dependencies: `TASK-017`.
  - Goal: Entscheiden und umsetzen, wie dem Modell im Story-Prompt kenntlich
    gemacht wird, dass ein Teil des Kontexts der Spielerseite noch nicht
    bekannt ist. Die Kontextauswahl filtert bewusst nicht nach `Visibility`,
    damit das Modell auf verdeckte Ziele hinarbeiten kann; der erste Wurf
    von `TASK-017` kennzeichnet den Unterschied im Prompt jedoch bewusst gar
    nicht. Beobachtet werden muss, ob das Modell dadurch verdeckte
    Plotpunkte vorzeitig ausspricht.
  - Completion criteria: Es ist entschieden, welche Sichtbarkeitsstufen als
    verdeckt gelten — mindestens `director_only`, gegebenenfalls auch Wissen
    anderer Figuren — und wie sie im Prompt erscheinen; die Regel für den
    Director Mode ohne Spielerfigur ist festgelegt; Projektion und
    Promptpaket setzen sie um und sind getestet.
  - Resolution: Vom Owner am 2026-12-26 abgelehnt: doppelt. Das Kennzeichnen
    von verborgenem Wissen ist Kriterium 3 von `TASK-080`, samt den offenen
    Fragen zu Sichtbarkeitsstufen und Director Mode.

- `TASK-026` **Automatischen Review der Änderungsvorschläge einführen**
  - Uid: a8b5f985-59d4-4591-b142-16bba7941397.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-08-17.
  - Priority: Important.
  - Dependencies: `TASK-021`.
  - Goal: Vorgeschlagene Änderungen automatisch und ohne nennenswerte
    Rechenlast auf Plausibilität prüfen, statt sie nur strukturell zu
    validieren. Der Review läuft ohne Benutzereingriff und hält den
    Spielfluss nicht an; seine Befunde sollen optional anzeigbar sein, damit
    sichtbar wird, wie oft und wobei das Modell danebenliegt.
  - Completion criteria: Das Delta-Schema führt je Änderung einen Beleg als
    wörtliches Zitat aus der Erzählung. Deterministische Prüfungen erzeugen
    je Änderung Befunde: der Beleg kommt in der Erzählung tatsächlich vor;
    die Bezeichnung einer neu vorgeschlagenen Entität ist in der Erzählung
    auffindbar; ein neuer Schauplatz ist genannt oder unverändert. Die
    vorhandene deutschsprachige Namenserkennung wird dafür wiederverwendet,
    statt eine zweite zu bauen. Befunde sind Hinweise, keine Ablehnung —
    strukturelle Fehler und Domainverstöße verwerfen den Vorschlag weiterhin
    ganz. Die Befunde sind abrufbar und im Live-Test sichtbar. Dokumentiert
    ist, was der automatische Review ausdrücklich nicht leisten kann.
  - Resolution: Vom Owner am 2026-12-26 abgelehnt: Belege (`TASK-027`),
    Belegprüfung (`TASK-076`), feste Regeln (`TASK-102`, `TASK-110`) und die
    Anzeige (`STORY-021`) gibt es inzwischen. Offen war nur noch, ob der Name
    einer neuen Entität in der Erzählung steht. Laut Auswertung in
    `TASK-083` sagen Belege nichts über die Relevanz.

- `TASK-127` **Kleine Funde aus dem Audit beheben**
  - Uid: f3bf7e66-4de0-4b0d-824e-0d0675b286f5.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die kleinen Funde, die bei der Umsetzung von `STORY-025`
    aufgefallen sind und dort nicht dazugehörten, sind behoben oder mit
    Begründung verworfen.
  - Completion criteria: 1. Die offenen Fragen aus den Notizen sind mit dem
    Owner entschieden.
    2. Jeder Fund aus der Spec ist behoben oder mit Begründung in den Notizen
    verworfen.
    3. Behobenes Verhalten ist mit einem Test abgesichert, der vorher
    fehlschlägt.
    4. Alle Tests, Typprüfung und Lint sind grün; betroffene Doku ist
    aktualisiert.
  - Summary: Ein paar Kleinigkeiten in Bedienung, Fehlermeldungen und Doku, die
    beim Audit aufgefallen sind. Dringend ist nichts davon.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Zehn Punkte
    behoben in Backend 0.9.5 und Frontend 0.7.11 (Merge ed1d893). Die Punkte
    2 und 6 bleiben mit Begründung in den Notizen unverändert, Punkt 10 ist
    der eigene Task `TASK-128`.

- `TASK-128` **Frontend-Tests nach `Frontend-Web/tests` umziehen**
  - Uid: 9285654c-96e4-4ad8-8299-a43d8b8884a1.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `TASK-127`.
  - Goal: Alle Tests der Oberfläche liegen in einem eigenen Ordner statt neben
    dem Code, und die Architekturregeln nennen für jeden Teil des Projekts den
    Ort seiner Tests.
  - Completion criteria: 1. Unter `Frontend-Web/src` liegt keine Testdatei
    mehr; alle liegen nach dem Schema der Testregel unter
    `Frontend-Web/tests`.
    2. Es laufen dieselben Tests wie vorher und sind grün; am Verhalten der
    Oberfläche ändert sich nichts.
    3. Typprüfung und Lint prüfen auch die umgezogenen Tests und sind grün.
    4. `Frontend-Web/tests/README.md` nennt die Befehle.
    5. Der Satz zum Ort der Tests steht in Abschnitt 6 der Architekturregeln.
  - Summary: Die Tests der Oberfläche ziehen in einen eigenen Ordner um, damit
    alle Tests leicht zu finden sind. Am Spiel ändert sich nichts.
  - Resolution: Vom Owner am 2026-12-26 als erledigt bestätigt. Umgezogen mit
    49026d2, Regeln und Anleitung mit 6230368 (Merge 89a9a76). Keine neue
    Version, weil sich am Spiel nichts ändert.

- `TASK-130` **Hauptquest beim Spielstart, Quests je Spiel abschaltbar**
  - Uid: 21cca886-bf69-4da3-b30c-f5f4f853bf8e.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Ein neues Spiel beginnt mit einer Hauptquest aus der Eröffnung, wenn der
    Spieler Quests eingeschaltet hat.
  - Completion criteria: 1. Die Eröffnung liefert eine Hauptquest; fehlt sie, gilt die
    Eröffnung trotzdem.
    2. Der letzte Schritt des Wizards zeigt sie, Titel und Beschreibung sind
    änderbar.
    3. Beim Bestätigen wird sie gespeichert und gehört allen Spielerfiguren.
    4. Quests lassen sich im Wizard und im laufenden Spiel je Spiel ein- und
    ausschalten; ausgeschaltet fragt die Eröffnung nach keiner.
    5. Das Feld neben der Geschichte zeigt die offene Hauptquest und ist ohne
    Quests ausgeblendet.
    6. Tests und Doku sind aktualisiert.
  - Summary: Deine Geschichte startet mit einer Hauptquest, die du vor dem Start
    anpassen kannst. Wer ohne Quests spielen will, schaltet sie aus.
  - Resolution: Vom Owner am 2026-12-27 als erledigt bestätigt. In `main` mit
    Backend 0.10.0 und Frontend 0.8.0 (Merge d3bbfc4).

- `TASK-131` **Erzählung verfolgt die Hauptquest**
  - Uid: 7d433b5c-2085-43ff-aca1-6981c70caa3b.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: `TASK-130`.
  - Goal: Die Erzählung gibt der offenen Hauptquest Raum, ohne den Spieler zu
    drängen.
  - Completion criteria: 1. Offene Ziele stehen mit ihren Figuren immer im Erzähl-Prompt,
    beendete nie, ohne Quests keine.
    2. Die Anweisung gibt eine Richtung vor, keinen Zwang; einer der Vorschläge
    zum Weiterspielen führt zur Hauptquest.
    3. Tests und Doku sind aktualisiert.
  - Summary: Die Geschichte behält deine Hauptquest im Blick, die Entscheidungen
    triffst weiter du.
  - Resolution: Vom Owner am 2026-12-27 als erledigt bestätigt. In `main` mit
    Backend 0.11.0 (Merge 746caec). Mit echtem Modell noch nicht geprüft, das
    macht `TASK-134`.

- `TASK-132` **Ende der Hauptquest erkennen und die nächste ableiten**
  - Uid: 5c2f3f6b-c357-42c0-9524-06aef7db8c38.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: `TASK-130`.
  - Goal: Ein Zug erkennt, wenn die Hauptquest erledigt oder gescheitert ist, und
    leitet danach die nächste ab.
  - Completion criteria: 1. Ein eigener Modellaufruf beendet die Hauptquest nur mit Beleg
    aus der Erzählung, freigegeben wie jede andere Änderung der Welt.
    2. Ist danach keine offen, leitet ein weiterer Aufruf die nächste ab, auch in
    Spielen, die ohne Hauptquest begonnen wurden.
    3. Scheitert ein Aufruf zweimal, bleibt der Zug gültig und die Ziele, wie sie
    sind.
    4. Ohne Quests oder ohne Weltverfolgung läuft keiner der beiden Aufrufe.
    5. Tests und Doku sind aktualisiert.
  - Summary: Das Spiel merkt, wenn du deine Hauptquest geschafft hast oder sie
    scheitert, und gibt dir die nächste.
  - Resolution: Vom Owner am 2026-12-27 als erledigt bestätigt. In `main` mit
    Backend 0.11.0 (Merge 746caec). Mit echtem Modell noch nicht geprüft, das
    macht `TASK-134`.

- `TASK-133` **Seite „Ziele“ mit Prüfen, Aufgeben und Wieder öffnen**
  - Uid: 8c293b4d-9cbb-4e0f-9b63-f24f89efda2e.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: `TASK-132`.
  - Goal: Der Spieler sieht alle Ziele seines Spiels und kann eines erneut prüfen
    lassen, aufgeben oder wieder öffnen.
  - Completion criteria: 1. „Ziele“ in der Navigation zeigt offene und beendete Ziele mit
    Beginn und Ende; ohne Quests ist der Eintrag ausgeblendet.
    2. „Noch mal prüfen“ prüft die Züge seit Beginn der Quest, höchstens die
    letzten 20, und zeigt das Ergebnis.
    3. „Aufgeben“ und „Wieder öffnen“ ändern das Ziel ohne Zug und sind während
    eines Zuges gesperrt; wieder öffnen geht nur, solange keine andere
    Hauptquest offen ist.
    4. Tests und Doku sind aktualisiert.
  - Summary: Unter „Ziele“ siehst du, was offen und was vorbei ist. Übersieht das
    Spiel ein Ende, lässt du es noch einmal prüfen.
  - Resolution: Vom Owner am 2026-12-27 als erledigt bestätigt. In `main` mit
    Backend 0.11.0 und Frontend 0.9.0 (Merge 746caec).

- `TASK-135` **Quests zählen, was schon geschafft ist**
  - Uid: 4af5d62b-7599-4390-bea1-9cb4c6136eaa.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Eine Quest hat ein bis drei Etappen mit fester Anzahl. Das Spiel
    zählt, was die Erzählung abschließt, und beendet die Quest erst, wenn alle
    Etappen voll sind.
  - Completion criteria: 1. Spielstart und nächste Quest legen Etappen an; eine
    einfache Quest hat eine mit Anzahl 1 und verhält sich wie bisher.
    2. Ein Zug zählt nur Abgeschlossenes, nichts doppelt, und erledigt die Quest
    erst mit der letzten Etappe.
    3. „Noch mal prüfen“ zählt Fehlendes nach und beendet die Quest nur, wenn
    dann alles voll ist.
    4. Wizard und „Ziele“ zeigen die Etappen und lassen sie ändern; ein falsch
    gezählter Eintrag lässt sich entfernen.
    5. Architekturregeln, Tests und Techdocs sind aktualisiert.
  - Summary: Verlangt eine Quest mehrere Dinge, siehst du „1 von 3“, und sie ist
    erst erledigt, wenn wirklich alles geschafft ist.
  - Resolution: Auftrag des Owners vom 2026-12-30, abgeschlossene Aufgaben nach Prüfung zu
    bestätigen: Kriterien am Code und mit allen Tests geprüft. In `main` mit
    Backend 0.12.0 und Frontend 0.10.0 (Merge 81fe6ab). Mit echtem Modell noch
    nicht geprüft, das macht `TASK-134`.

- `TASK-136` **Nach dem Ende einer Hauptquest eine neue starten**
  - Uid: 5432d411-fc1d-4858-877a-da15db767e6c.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: `TASK-133`.
  - Goal: Endet eine Hauptquest, sieht der Spieler das in der Geschichte und
    entscheidet selbst, wann eine neue beginnt.
  - Completion criteria: 1. Endet eine Hauptquest in einem Zug, steht unter dem
    Abschnitt, ob sie erledigt oder gescheitert ist, mit dem Knopf „Neue
    Hauptquest starten“. Mit dem nächsten Zug verschwindet die Karte.
    2. Auf der Seite „Ziele“ steht der Knopf, solange keine Hauptquest offen ist,
    auch nach dem Aufgeben und in Spielen, die ohne Hauptquest laufen.
    3. Der Knopf bringt einen Vorschlag der KI; Titel und Beschreibung sind
    änderbar, „Anderer Vorschlag“ bringt einen neuen, erst „Starten“ speichert.
    4. Kein Zug legt mehr von allein eine Hauptquest an.
    5. Tests und Doku sind aktualisiert.
  - Summary: Ist deine Hauptquest vorbei, sagt dir das Spiel Bescheid. Du
    spielst weiter, solange du magst, und holst dir auf Knopfdruck eine neue.
  - Resolution: Auftrag des Owners vom 2026-12-30, abgeschlossene Aufgaben nach Prüfung zu
    bestätigen: Kriterien am Code und mit allen Tests geprüft. In `main` mit
    Backend 0.13.0 und Frontend 0.11.0 (Merge be9079d). Mit echtem Modell noch
    nicht geprüft, das macht `TASK-134`.

- `TASK-140` **Schlüssel für Modal-Konten selbst anlegen und Datei-Konten übernehmen**
  - Uid: dba5e9d1-a8e2-40ef-bb3d-8b82da4cbe60.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-30.
  - Priority: Normal.
  - Dependencies: `TASK-129`.
  - Goal: Der Owner kann Modal-Konten ohne Handarbeit auf dem Server in der
    Oberfläche anlegen und ändern, auch die aus der Datei.
  - Completion criteria: 1. `./story-starter upgrade` legt den fehlenden
    Schlüssel in `scene_image.secrets.toml` an und ändert einen vorhandenen nie.
    2. Das Backend liest den Schlüssel nur aus dieser Datei.
    3. Beim Start werden Datei-Konten verschlüsselt in die Datenbank übernommen;
    Kennungen und Auswahl bleiben, jedes Konto erscheint einmal.
    4. Tests mit nachgestellten Konten und die Techdocs sind aktualisiert.
  - Summary: Nach einem Upgrade kannst du alle Modal-Konten direkt in den
    Einstellungen ändern, ohne selbst einen Schlüssel zu erzeugen.
  - Resolution: Auftrag des Owners vom 2026-12-30, abgeschlossene Aufgaben nach Prüfung zu
    bestätigen: Kriterien am Code und mit allen Tests geprüft. In `main` mit
    Backend 0.14.0 und Frontend 0.11.3 (Merge 068433a). Auf dem Server und mit
    echtem Modal-Konto noch nicht ausgeführt.

- `TASK-129` **Mehrere Modal-Konten für Szenenbilder, Auswahl in der Oberfläche**
  - Uid: 7e2b4ba6-55c7-4136-a8ae-a1e2cc88747f.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Owner kann mehrere Modal-Konten auf dem Server einrichten und in
    den Einstellungen wählen, welches davon neue Szenenbilder rendert.
  - Completion criteria: 1. `scene_image.secrets.toml` nimmt mehrere Konten mit
    Name, Adresse und Token auf; das bisherige Format mit einem Konto geht
    weiter.
    2. Der Admin wählt das Konto unter Einstellungen → Bilder. Die Auswahl gilt
    für alle Spiele ab dem nächsten Bild, ohne Neustart.
    3. Das Konto wird am Bild gespeichert; beide Stufen laufen darüber, ein
    Wechsel stört kein Bild in Arbeit.
    4. Fehlt das gewählte Konto in der Datei, wird mit einer Meldung abgelehnt.
    Die App nimmt nie von sich aus ein anderes.
    5. Tokens und Adressen liegen in der Datenbank nur verschlüsselt, und der
    Server gibt sie nie an den Browser zurück.
    6. Tests mit zwei nachgestellten Konten und die Techdocs sind aktualisiert.
  - Summary: Du kannst mehrere Modal-Konten in den Bild-Einstellungen oder in
    einer Datei auf dem Server anlegen und auswählen, über welches die nächsten
    Bilder laufen.
  - Resolution: Vom Owner am 2026-12-30 als erledigt bestätigt, Kriterium 5 dabei an
    die Entscheidung vom selben Tag angepasst. In `main` seit Backend 0.9.6 und
    Frontend 0.7.12, Konten in der Oberfläche seit Backend 0.13.1 und Frontend
    0.11.2. Mit echtem Modal-Konto noch nicht geprüft.

- `TASK-139` **Spielstart nutzt denselben Quest-Ersteller wie das laufende Spiel**
  - Uid: 35078405-ae8f-4fe4-a4aa-43ff890b3d67.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Completed.
  - Created: 2026-12-30.
  - Priority: Normal.
  - Dependencies: `TASK-138`.
  - Goal: Es gibt nur noch einen Quest-Ersteller. Er leitet die erste
    Hauptquest aus Startidee und Eröffnung ab und jede weitere aus dem
    bisherigen Verlauf.
  - Completion criteria: 1. Die Hauptquest am Spielstart entsteht in einem
    eigenen Aufruf über `DeriveMainQuest`, gleichzeitig mit der Extraktion,
    soweit die Einstellung es zulässt.
    2. Spielstart und laufendes Spiel teilen Prompt, Wiederholung und Kürzung.
    3. Die Eröffnung liefert keine Hauptquest mehr; ihre Prompt-Aufgabe und
    ihr Schemafeld sind entfernt.
    4. Scheitert der Aufruf zweimal, entsteht der Vorschlag ohne Hauptquest.
    Ohne Quests findet kein Aufruf statt.
    5. Architekturregeln, Interface-Docs und Techdocs sind angepasst, alle
    Tests laufen.
  - Summary: Die erste Quest entsteht auf demselben Weg wie jede spätere.
  - Resolution: Implemented and verified (not yet with a real language model),
    confirmed by the owner on 2026-12-30.

- `TASK-141` **Anmeldung über das Backend, Anbieter austauschbar**
  - Uid: 5275b331-2293-4b9b-b059-a1ddf74fd53d.
  - Type: Task.
  - Parent: None.
  - Status: Completed.
  - Created: 2026-12-30.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Das Backend meldet den Nutzer beim Anbieter an und merkt sich die
    Anmeldung als Sitzung. Der Browser hat nur ein Cookie, das Frontend kennt
    den Anbieter nicht mehr. Was an Keycloak besonders ist, steht an einer
    Stelle in der Infrastruktur; Keycloak bleibt der einzige Anbieter.
  - Completion criteria: 1. Ein Klick auf „Anmelden“ führt über das Backend
    zu Keycloak und zurück auf die vorherige Seite; das Backend legt dabei
    eine Sitzung an.
    2. Ohne Sitzung steht oben rechts „Anmelden“. Wer eine geschützte Seite
    öffnet, kommt direkt zur Anmeldung und danach auf diese Seite; endet die
    Sitzung bei offener Seite, erscheint die Startseite.
    3. Nach dem Abmelden lehnt das Backend jede weitere Anfrage mit dem alten
    Cookie ab, auch aus anderen Tabs.
    4. Im Browser liegt kein Token; `keycloak-js` ist entfernt.
    5. Sitzungen überstehen einen Neustart des Backends und laufen nach der
    festgelegten Zeit ab.
    6. Schreibende Anfragen von fremden Adressen werden abgelehnt.
    7. Ein Test belegt mit einem zweiten, erfundenen Profil, dass ein
    Anbieter mit anderen Adressen und Claims ohne Änderung an API, Anwendung
    und Frontend funktioniert.
    8. Mit dem echten Keycloak sind geprüft: Anmelden, Neuladen, Abmelden mit
    zwei Tabs, Admin-Seite mit und ohne Rolle; vorhandene Spiele sind weiter
    sichtbar.
    9. Architekturregeln, Interface-Docs, Kataloge und Techdocs sind
    angepasst, samt Anleitung für ein bestehendes Realm; alle Tests laufen.
  - Summary: Das Backend übernimmt die Anmeldung und merkt sie sich. Abmelden
    wirkt sofort überall, und der Anbieter lässt sich austauschen, ohne das
    Frontend anzufassen.
  - Resolution: Vom Owner am 2026-12-30 als erledigt bestätigt; die Anmeldung läuft
    bei ihm in Firefox und DuckDuckGo. In `main` seit Backend 0.15.0 und Frontend
    0.12.0, gemeinsame Adresse seit Backend 0.15.1 und Frontend 0.12.2.

- `TASK-143` **Anbieterprofil für Auth0 im Backend**
  - Uid: 432968c2-70c4-4d03-b84f-a8cf625961ff.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Das Backend meldet Nutzer wahlweise über Auth0 an; der Anbieter wird wie
    bisher per Einstellung gewählt.
  - Completion criteria: 1. Mit `STORY_GAME_AUTH_PROVIDER=auth0` funktionieren Anmelden und
    Abmelden, und Tests prüfen das Profil.
    2. Die Rolle `admin` und der Benutzername werden aus dem ID-Token
    gelesen.
    3. Die Anmeldung mit Keycloak funktioniert unverändert.
    4. Die Einstellungen für Auth0 stehen in den Techdocs.
  - Summary: Damit du dich online über Auth0 anmelden kannst.
  - Resolution: Vom Owner am 2026-12-31 als abgeschlossen bestätigt.

- `TASK-144` **Auth0 einrichten und Anmeldung prüfen**
  - Uid: 7dd5257a-652d-4d0b-a4f9-d53807bb48fe.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: Completed.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: `TASK-143`.
  - Goal: In Auth0 sind Anwendung, Rolle und Nutzer so eingerichtet, dass sich nur
    der Owner und Eingeladene anmelden können.
  - Completion criteria: 1. Die Anwendung in Auth0 hat die Rückkehradressen für Anmelden und
    Abmelden.
    2. Die Rolle `admin` steht für den Owner im ID-Token.
    3. Selbst registrieren ist abgeschaltet.
    4. Der Owner hat sich mit dem Backend über Auth0 angemeldet.
    5. Die Schritte stehen in den Techdocs, ohne Geheimnisse.
  - Summary: Die Einrichtung bei Auth0; die Klicks dort machst du selbst.
  - Resolution: Vom Owner am 2026-12-31 als abgeschlossen bestätigt.

- `TASK-150` **Prompts und Einstellungen in die Online-Datenbank übernehmen**
  - Uid: a9533767-ffb7-4af7-8f4e-1ae2d6dd3a0c.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: No.
  - Status: Rejected.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: `TASK-145`, `TASK-146`.
  - Goal: Die lokal gepflegten Prompts und Einstellungen stehen auch online,
    ohne Spielstände und Nutzerdaten.
  - Completion criteria: 1. Ein Befehl überträgt Prompts, aktiven
    Prompt-Satz, Modellwahl, Spiel- und Bildeinstellungen und den
    Bildkatalog in eine Zieldatenbank.
    2. Spielstände, Eingaben, Bilder, Anmeldungen und Bildkonten werden nicht
    übertragen; lokale Nutzerkennungen kommen nicht mit.
    3. Wiederholtes Übertragen führt zu keinen doppelten Einträgen, und die
    lokale Datenbank bleibt unverändert.
    4. Tests und Techdocs sind aktualisiert.
  - Summary: Online startest du mit deinen Prompts und Einstellungen, aber
    ohne Spielstände.
  - Resolution: Abgelehnt vom Projekt-Owner am 2026-12-31: online genügen die
    Standard-Prompts, Einstellungen und Bildkatalog lassen sich in der
    Oberfläche setzen.
