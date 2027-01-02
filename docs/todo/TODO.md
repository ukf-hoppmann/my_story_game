# Project Backlog

Active project work: open, in progress, or awaiting a project-owner decision.
Completed and rejected items are moved to `archive.md`; per-item notes and
specs live in `items/<ID>/`.

Format: Claude_Harness backlog format version 3. The rules are defined in
`docs/techdocs/interfaces.md` of the ToDo Viewer.

## Work items

- `TASK-049` **Wissen und Sichtbarkeit im Backend befüllen**
  - Uid: 03ccb993-68e4-45ac-9d53-87d5a96854b5.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
  - Created: 2026-10-14.
  - Priority: Normal.
  - Dependencies: `TASK-138`.
  - Goal: Wissenseinträge (wer erfährt welchen Fakt in welchem Zug) und die
    Sichtbarkeit von Fakten werden bei Initialisierung und Storyzug
    tatsächlich befüllt, statt nur im Modell zu existieren. Das Vergessen von
    Wissen gehört zu `TASK-096`.
  - Completion criteria: 1. Initial- und Turn-Extraktion erzeugen
    GrantKnowledge-Operationen mit learned_at = Zugnummer.
    2. Neue Fakten erhalten statt pauschal public eine Sichtbarkeit (public,
    player_known, actor_known mit actor_id, director_only): Die Extraktion
    nennt, ob ein Fakt geheim ist und wer ihn kennt, die Anwendung berechnet
    daraus die Stufe.
    3. Tests decken Freigabe und Persistenz beider Punkte ab.
  - Summary: Heute legt niemand Wissenseinträge an, und alle Fakten sind
    öffentlich. Welt-Ansicht und Story-Prompt können Wissen und Sichtbarkeit
    erst sinnvoll nutzen, wenn das Backend sie befüllt.

- `TASK-138` **Spielstart nutzt dieselbe Extraktion wie ein Zug**
  - Uid: 9fece285-1f72-4425-a330-37606507d4f7.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
  - Created: 2026-12-30.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Welt am Spielstart entsteht mit derselben Extraktion wie in
    jedem Zug, angewendet auf eine leere Welt. Eigener Aufruf, eigenes Schema
    und eigener Prompt der Start-Extraktion entfallen.
  - Completion criteria: 1. Der Spielstart ruft nach der Eröffnung
    `ExtractStoryTurnChanges` mit leerer Welt auf; Aufteilung und Zahl
    gleichzeitiger Aufrufe folgen denselben Einstellungen wie im Zug.
    2. Port, Adapter, Schema und Prompt-Aufgabe der bisherigen
    Start-Extraktion sind entfernt.
    3. Der Titelvorschlag kommt mit der Eröffnung; fehlt er, gilt der
    bisherige Ersatztitel.
    4. Freigabe, Startschauplatz, Abgleich mit der vorgegebenen Figur und
    Bestätigung verhalten sich wie bisher.
    5. Architekturregeln, Interface-Docs und Techdocs sind angepasst, alle
    Tests laufen.
    6. Mit dem Extraktionsmodell des Owners sind mindestens drei Spielstarte
    geprüft: Figuren, Schauplatz, Aufenthalte und dauerhafte Fakten.
  - Summary: Der Start läuft wie jeder Zug: erst die Geschichte, dann
    dieselben drei Aufrufe für die Welt.

- `STORY-012` **Szenenbild per Knopfdruck erzeugen (Modal Z-Image)**
  - Uid: 05a487c8-1beb-4751-b425-34bd22c10f87.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
  - Created: 2026-10-04.
  - Area: Story-Workflow, LLM-Integration, API und Web-Frontend (Play).
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Spieler kann zur aktuellen Szene ein Bild erzeugen lassen: ein
    zusätzlicher LLM-Call macht aus den letzten Zügen einen Bildprompt,
    Modal (Z-Image Turbo, optional mit SDXL-Refine) rendert das Bild, es
    wird in Postgres gespeichert und im Play-Screen angezeigt. Das Feature
    ist per Konfiguration abschaltbar, weil der Zielbetrieb Modal ggf. nicht
    erreicht.
  - Completion criteria: 1. `[scene_image] enabled=false` in der
    App-Konfiguration schaltet das Feature ab; die API meldet das über eine
    Capability-Abfrage, und das Frontend blendet den Button aus. 2. Ein POST
    erzeugt asynchron ein Bild (202, Status pending/ready/failed) aus den
    letzten N Zügen; Modell und Refine (an/aus, Stärke) sind pro Anfrage
    wählbar. 3. Bilder und Prompts liegen in Postgres, nur Run-Mitglieder
    können sie lesen. 4. Fehler (Prompt-LLM, Modal) werden als typisiertes
    Ergebnis am Bild gespeichert, ohne automatischen Retry. 5.
    Implementierungstests laufen ohne echtes Modal; ein Livetest gegen Modal
    ist als eigener Task erfasst. 6. Technische Doku, Entscheidungsnotiz und
    Tagesbericht sind aktuell.
  - Summary: Szenenbild-Feature: Knopf im Play-Screen, Bildprompt per LLM,
    Rendering über Modal (Z-Image Turbo, optional Refine), Speicherung in
    Postgres, abschaltbar per Konfiguration.

- `TASK-035` **Turn-Chronik im Zustand paginieren statt vollständig zu laden**
  - Uid: 14bc4b5a-9b0d-418f-a17f-563277d193ba.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-09-17.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Beim Laden des Spielzustands kommt immer die vollständige Turn-Liste
    seit Spielbeginn mit (`StoryStateModel.turns` in
    `Backend/src/story_game/api/schemas/state.py`): bei `GET
    /api/v1/runs/{run_id}` und im `state` des `TurnResultModel`, das `GET
    …/inputs/{input_id}` nach einem fertigen Zug liefert. Das soll durch
    dynamisches Nachladen ersetzt werden: standardmäßig nur die letzten N
    Turns (z. B. 3), mit einer Möglichkeit für die Play-Chronik
    (`Frontend-Web/src/routes/Play/`), beim Scrollen ältere Turns
    nachzuladen. `POST …/turns` ist davon nicht mehr betroffen: Es liefert
    seit der Umstellung auf Hintergrund-Züge nur noch die ID der Eingabe.
  - Completion criteria: 1. Entschieden und dokumentiert ist, ob und wie
    ein Turn-Pagination-Parameter am GET-Endpunkt aussieht (Cursor oder
    Offset, Seitengröße, Sortierrichtung).
    2. Entschieden und dokumentiert ist, ob das Ergebnis eines fertigen Zugs
    (`GET …/inputs/{input_id}`) weiter den ganzen `state` trägt.
    3. Entschieden und dokumentiert ist, wie das mit der abschnittsweisen
    `story.summaries`-Kette aus `TASK-032` zusammenspielt (die Abschnitte
    sind bereits kompakt und müssten nicht zwingend betroffen sein).
    4. Ein Laden des Zustands überträgt nicht mehr sämtliche Turns seit
    Spielbeginn; die Play-Chronik kann ältere Turns bei Bedarf nachladen
    (z. B. beim Scrollen ans obere Ende); Reihenfolge und lückenlose
    Sequenznummern bleiben für den Client nachvollziehbar.
    5. Tests belegen das Pagination-Verhalten (Grenzen, leere/kurze Chronik,
    Nachladen) sowohl API- als auch frontendseitig.
  - Summary: Bei jedem Laden wird die ganze Geschichte übertragen. Danach
    kommen zuerst nur die letzten Züge, ältere erst beim Hochscrollen.

- `TASK-041` **Szenenbild live gegen Modal verifizieren**
  - Uid: 17677b86-afc6-4fd7-8e0b-6d8f224cd973.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-04.
  - Area: Betrieb und Diagnose.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Das Szenenbild-Feature wird einmal mit echtem Modal-Token und
    echtem Prompt-LLM Ende-zu-Ende geprüft, inklusive Refine, Kaltstart und
    Fehlerfall. Das kostet Geld und läuft nur nach ausdrücklicher Freigabe
    des Owners.
  - Completion criteria: 1. Der Katalog wird mit einer echten, lokalen
    Katalogdatei in der Admin-Oberfläche importiert; die Admin-Einstellung
    (Modell, LoRAs, Refine) wird gespeichert.
    2. Ein Bild entsteht ohne und mit Refine; ein Bild mit einer LoRA zeigt
    ihre Wirkung, die Trigger-Wörter stehen im gespeicherten Prompt.
    3. Je ein Bild mit Prompt-Stil TAGS und SENTENCES zeigt den passenden
    Prompt; Zusatz-Prompt, Einschränkungen und Genre-Stil sind im
    Prompt erkennbar.
    4. Ein abgelehntes Token wird als gespeicherter Fehler am Bild sichtbar.
    5. Das Ergebnis steht im Tagesbericht.
  - Summary: Manueller Livetest gegen Modal, nur mit Freigabe, weil
    kostenpflichtig.

- `TASK-025` **Historische Daten in den Turn-Kontext aufnehmen**
  - Uid: 192f7c71-f6b3-48f1-9725-ec143d3d5179.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-08-17.
  - Area: Story-Workflow.
  - Priority: Prospective.
  - Dependencies: `TASK-015`.
  - Goal: Bezugnahmen auf Vergangenes im Prompt auflösbar machen. Die
    Kontextauswahl liest heute ausschließlich die aktuelle Revision. Sagt
    der Spieler „ich gehe zurück", weiß das Modell nur dann was gemeint ist,
    wenn der frühere Ort zufällig noch in den letzten Zügen oder der
    Zusammenfassung vorkommt. Die Information liegt vollständig in der
    Datenbank — jede Revision hält einen kompletten Weltsnapshot, alte
    Revisionen werden nie gelöscht — sie erreicht nur den Prompt nicht.
  - Completion criteria: Entschieden und umgesetzt ist, welcher historische
    Ausschnitt in den Kontext gelangt — mindestens der vorherige Schauplatz,
    gegebenenfalls frühere Aufenthaltsorte oder entfernte Tatsachen. Die
    Auswahl bleibt deterministisch und budgetiert; die Herkunft der
    historischen Daten ist im Prompt als solche erkennbar, damit das Modell
    Vergangenes nicht als Gegenwart erzählt.

- `TASK-037` **Strikte JSON-Schema-Ausgabe der Erzähl-Calls live gegen Gemini und Groq verifizieren**
  - Uid: 1c1a96d9-7629-4d29-852b-0bc833405ace.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-09-21.
  - Priority: Important.
  - Dependencies: `TASK-033`.
  - Goal: `TASK-033` hat `story_generation` und `story_initialization` von
    Fließtext auf striktes `response_format.json_schema` umgestellt
    (`narration_wire.py`, `story_generation_wire.py` und
    `story_initialization_wire.py` in
    `Backend/src/story_game/infrastructure/llm/openai_compatible/`). Mit LM
    Studio liefen damit inzwischen ganze Testspiele (`TASK-104`). Ob Gemini
    und Groq das strikte Schema real zuverlässig einhalten, ist offen: Dort
    ist nur mit Mocks und Doubles geprüft. Ein Verstoß träfe jeden Zug, nicht
    nur Randfälle.
  - Completion criteria: 1. Für Gemini und Groq ist mit echten Aufrufen
    belegt, dass Erzählung und `continuation_options` schemakonform
    zurückkommen.
    2. Abweichendes Verhalten je Provider ist dokumentiert und, wo nötig, im
    jeweiligen Wire behandelt (z. B. Fallback oder provider-spezifische
    Schema-Formulierung).
    3. Die Live-Prüfung ist als ausführbarer, standardmäßig übersprungener
    Test hinterlegt, analog zu den bestehenden `--run-lmstudio-live`-Tests.
  - Summary: Mit LM Studio funktioniert die feste Antwortform. Ob Gemini und
    Groq sie auch einhalten, ist noch nie mit echten Aufrufen geprüft.

- `TASK-031` **Gegenstände im Wizard-Review einer Figur zuordnen können**
  - Uid: df1cf00a-e9ff-4062-9bdb-04209b75b753.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-09-14.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Im Review-Schritt des Wizards kann ein vorgeschlagener Gegenstand
    aktuell nur entfernt werden (`itemDecisions` in
    `Frontend-Web/src/features/wizard/wizardSlice.ts`, `ItemDecisionModel` in
    `Backend/src/story_game/api/schemas/runs.py` und `ItemDecision` in
    `Backend/src/story_game/application/confirm_game_run_proposal.py` kennen
    nur `removed`). Stattdessen soll jeder Gegenstand bei der Erstellung frei
    einer beliebigen vorgeschlagenen Figur (Spieler oder NPC) zugeordnet
    werden können, analog zur bestehenden Spieler/NPC-Rollenwahl bei Figuren.
    Zusätzlich wird eine neue Warnung eingeführt, wenn ein Gegenstand noch
    keiner Figur zugeordnet ist. Diese Warnung darf frühestens erscheinen,
    nachdem der Nutzer die Rollenwahl der Figuren (Spieler/NPC) abgeschlossen
    hat, nicht schon vorher (z. B. nicht sofort beim Laden des Vorschlags).
    Sonderfall Spielerfigur: Gibt der Nutzer eine Figur an, steht sie immer im
    Vorschlag (`ReconcileSeedCharacter`, `llm-integration` §6a-2). Offen ist
    nur noch, was gilt, wenn der Nutzer keine Figur angibt und im Vorschlag
    keine passende steht.
  - Completion criteria: 1. `ItemDecision` (Frontend und Backend) trägt
    zusätzlich zu `removed` eine optionale Besitzer-Entity-ID; die Wizard-UI
    bietet pro Gegenstand eine Auswahl aus den nicht entfernten Figuren,
    analog zu den Chips der Charakter-Zuordnung.
    2. `ConfirmGameRunProposal` übernimmt die gewählte Zuordnung als
    `POSSESSES`-Beziehung (`RelationKind.POSSESSES`) im persistierten
    WorldState; eine fehlende Zuordnung bleibt zulässig, löst aber die neue
    Warnung aus.
    3. Die Warnung erscheint nachweislich (Test) nicht, solange noch nicht
    jede Figur eine Spieler/NPC-Rolle hat, und erscheint danach für jeden
    noch nicht zugeordneten Gegenstand.
    4. Eine Zuordnung zum Spieler ist auch dann möglich, wenn der
    Spielercharakter im Vorschlag nicht als Figur vorkommt (entschieden und
    getestet).
    5. Tests belegen Zuordnung, Zeitpunkt der Warnung und die Übernahme der
    Besitzbeziehung im WorldState.
  - Summary: Beim Anlegen eines Spiels lässt sich ein Gegenstand bisher nur
    entfernen. Danach kann man ihn einer Figur geben und wird gewarnt, wenn
    einer niemandem gehört.

- `EPIC-002` **LLM-Anbindung und Storyzug-Workflow**
  - Uid: f8e04710-5469-47bc-87c2-b92e8076acb9.
  - Type: Epic.
  - Status: In progress.
  - Created: 2026-08-07.
  - Area: LLM-Integration und Story-Workflow.
  - Priority: Important.
  - Dependencies: `EPIC-001`.
  - Goal: Einen vollständigen, providerunabhängigen Storyzug aus Modell- und
    Promptkatalogen, tatsächlichen Modellaufrufen, Story-Erzeugung,
    WorldState-Extraktion, fachlicher Freigabe und atomarem Turn-Commit
    zusammensetzen.
  - Completion criteria: Die sieben zugehörigen Stories sind umgesetzt und
    integriert. Ein vollständiger Storyzug kann zuerst aus einem
    Initialprompt einen StoryState und danach einen WorldState bilden, den
    initialen GameState atomar anlegen, den relevanten fortlaufenden
    GameState-Kontext verwenden, normalisierte Story-Prosa erzeugen,
    strukturierte Extraktionsvorschläge fachlich prüfen und ausschließlich
    einen abgeschlossenen StoryTurn mit der resultierenden
    GameState-Revision persistieren. Modellaufrufe, Rohantworten,
    ProposedChangeSets und Validierungsergebnisse bleiben transient.

- `TASK-053` **Backend-Tests nach dem Harness-Testschema umstrukturieren**
  - Uid: a8b3ef66-ddce-4e12-b205-c58195b5de32.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-11-25.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Backend-Tests folgen der Testing-Regel des Harness:
    Implementierungstests unter `Backend/tests/implementation/`
    (unit/integration, Unit-Tests spiegeln die Quellstruktur),
    Funktionalitätstests nur auf Aufruf unter
    `Backend/tests/functional/<Funktion>/`, und eine
    `Backend/tests/README.md` mit den Befehlen.
  - Completion criteria: 1. Die bestehenden Tests aus `api/`,
    `application/`, `architecture/`, `domain/`, `infrastructure/` und
    `persistence/` liegen in `implementation/unit` bzw.
    `implementation/integration`.
    2. Live-Tests (z. B. Marker `lmstudio_live`) sind als
    Funktionalitätstests eingeordnet oder bewusst als Integrationstests
    markiert.
    3. `Backend/tests/README.md` nennt den Befehl für alle
    Implementierungstests, den Befehl für einen Funktionalitätstest mit
    Beispiel und die Liste der Funktionalitätstests.
    4. pytest-Konfiguration, conftest-Dateien und Imports sind angepasst;
    alle Implementierungstests laufen grün.
  - Summary: Die Backend-Tests sind noch nach Schichten sortiert und sollen
    in die Ordnerstruktur der Harness-Testregel umziehen.

- `TASK-063` **Szenenbild-Papierkorb: Ansicht, Wiederherstellen und endgültiges Löschen planen**
  - Uid: 93767526-f831-469f-b1fe-f808c47a45fb.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Auf das Inaktivieren von Szenenbildern (Papierkorb-Icon am Bild,
    archiviert nur) folgt der Rest des Lebenszyklus nach Architekturregel 10:
    eine Papierkorb-Ansicht, in der die inaktivierten Bilder des Spiels zu
    sehen sind, das Wiederherstellen und das endgültige Löschen (Purge, nur
    für archivierte Bilder). Zuerst wird geplant, wie das aussieht und
    umgesetzt wird.
  - Completion criteria: 1. Ein abgestimmter Plan liegt vor (Ansicht,
    Zugriff auf archivierte Bilder, Restore, Purge, Sicherheitsabfrage,
    Umgang mit Bildern, die ein Zurückspulen archiviert hat). 2. Bei
    Umsetzung: Restore und Purge sind getrennte Leaves mit typisiertem
    Ergebnis je Bild; Purge wirkt nur auf archivierte Bilder. 3. Tests und
    Doku sind aktualisiert.
  - Summary: Folgearbeit zum Papierkorb für Szenenbilder: Ansicht der
    gelöschten Bilder, Wiederherstellen und endgültiges Löschen.

- `TASK-071` **Katalogeinträge archivieren, wiederherstellen und löschen (Bildmodelle und LoRAs)**
  - Uid: 40300613-45f0-4944-b58c-e92cab69cf2f.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-17.
  - Priority: Prospective.
  - Dependencies: `TASK-065`, `TASK-066`.
  - Goal: Bildmodelle und LoRAs lassen sich nach Regel 10 (aktiv, archiviert,
    gelöscht) entfernen; Einträge in Gebrauch sind geschützt.
  - Completion criteria: 1. Archive, Restore und Purge sind getrennte Leaves
    für Modelle und LoRAs; ein Composite löst Sammelentfernung mit
    `RemovalMode` aus.
    2. Gesperrt sind Einträge, die die aktive Einstellung oder ein
    gespeichertes Bild noch nutzt (Grund `in_use`).
    3. Admin-API und Oberfläche für Archiv und Papierkorb; Tests.
  - Summary: Spätere Pflege: Katalogeinträge ablegen und löschen, mit Schutz
    für Genutztes.

- `TASK-072` **LoRA-Auswahl durch eine LLM (Erweiterung der Bildsteuerung)**
  - Uid: fae138e4-c711-49b2-8c6c-d72f22237b8a.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-17.
  - Priority: Prospective.
  - Dependencies: `TASK-068`.
  - Goal: Statt fester Auswahl wählt eine LLM aus den kompatiblen, aktiven
    LoRAs mit Kurzbeschreibung und Hinweisen die zur Szene passenden,
    innerhalb von `max_loras`; die Auswahl wird gegen den Katalog geprüft.
  - Completion criteria: 1. Port `ImageLoraSelector` mit zwei
    Implementierungen (feste Admin-Auswahl, LLM); die Einstellung wählt den
    Modus.
    2. Die LLM sieht nur kompatible LoRAs; Namen, Gewichte und Anzahl werden
    vor dem Render geprüft; Sensibel-Marker wird beachtet.
    3. Tests für Auswahl, Fehlerfall und Fallback auf die feste Auswahl.
  - Summary: Später: Die LLM wählt passende LoRAs zur Szene, der Rahmen dafür
    ist vorbereitet.

- `TASK-080` **Story-Prompt überarbeiten**
  - Uid: ecb024c9-f141-43c0-851d-0a8b81510845.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Sammelbecken für alles, was am Prompt des nächsten Story-Texts
    (`generate_story.py`, `story_prompt_sections.py`, Prompt-Paket
    `story.base`) auffällt und überarbeitet werden muss. Die Spielerfigur ist
    im Weltausschnitt inzwischen gekennzeichnet (`TASK-125`). Zuerst kommt die
    Altersvorgabe für romantische Szenen, die heute nur im Genre Romantik
    gilt. Danach vor allem: Verborgenes von Bekanntem trennen, Wissenszeilen
    mit Inhalt, Welt-Prämisse, Kürzen nach Wichtigkeit und ein längeres
    Gedächtnis.
  - Completion criteria: 1. Die gesammelten Punkte sind bewertet und
    entweder umgesetzt oder als eigene Items ausgegliedert.
    2. Der Story-Prompt benennt die Spielerfigur ausdrücklich und bindet
    `[user_prompt]` an sie.
    3. Der Story-Prompt trennt Wissen der Spielerfigur von verborgenem
    Wissen. Festgelegt ist, welche Sichtbarkeitsstufen als verborgen gelten
    und was im Director Mode ohne Spielerfigur gilt (aus `TASK-018`).
    4. An romantischen und erotischen Momenten sind nur Erwachsene beteiligt:
    Die Vorgabe gilt unabhängig von Genre und Inhaltsprofil in allen
    Prompt-Sätzen, für Eröffnung, Züge und Szenenbilder.
    5. Die Änderungen sind getestet und in den Techdocs beschrieben.
  - Summary: Sammel-Task für Mängel am Story-Prompt. Zuerst die Altersvorgabe
    für romantische Szenen in allen Genres; danach verborgenes Wissen,
    Gedächtnis und die Frage, warum die Story mit der Zeit konfus wird.

- `TASK-081` **Neue Kreaturen und Fraktionen aus der Zug-Extraktion als Akteure anlegen**
  - Uid: 947efac5-8496-4587-9571-84d5580c74b4.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: `TASK-090`.
  - Goal: Kreaturen und Fraktionen, die ein Zug neu einführt, bekommen eine
    Akteursrolle, damit sie Dinge besitzen und andere kennen können. Beim
    Spielstart und im Zug gilt dieselbe Regel; dafür ist auch der Spielstart
    anzupassen, der heute nur Figuren zu Akteuren macht. Neue Figuren
    behandelt `TASK-090`.
  - Completion criteria: 1. Ein Testzug mit einer neuen Kreatur und einer
    neuen Fraktion, die je einen Gegenstand besitzen, wird angenommen.
    2. Spielstart und Zug vergeben die Akteursrolle für dieselben Typen.
    3. Orte und Gegenstände bleiben ohne Akteursrolle.
    4. Bestehende Spielstände sind geprüft und bei Bedarf nachgezogen
    (Migration oder bewusste Entscheidung, dokumentiert).
    5. Das Verhalten ist in `llm-integration.md` bzw. der Doku festgehalten.
  - Summary: Ein im Spiel auftauchender Wolf oder eine Gilde soll später auch
    etwas besitzen und jemanden kennen können; Figuren kommen zuerst in einem
    eigenen Task.

- `STORY-022` **Vergessen und Verlieren: Wissen, Fakten und Gegenstände**
  - Uid: 8f87e3c1-55ae-431f-90f1-b5510d7035dc.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Spielwelt sammelt nur, was zählt, und lässt Überholtes los:
    Fakten gelten über die Szene hinaus und werden nur dann aufgenommen,
    kurzlebige Fakten laufen ab. Gegenstände, die weitergegeben, abgelegt,
    verbraucht oder zerstört werden, und Wissen, das eine Figur vergisst,
    verschwinden aus den Eingaben für die Prompts, bleiben aber als Historie
    nachvollziehbar. Die Lösung bleibt erweiterbar, etwa um weitere Regeln für
    Gegenstände.
  - Completion criteria: 1. Der Zweck von Fakten ist festgelegt und
    dokumentiert; die Extraktion nimmt Handlungen, Gesprochenes, Stimmungen
    und die momentane Lage nicht mehr als Fakten auf (`TASK-092`).
    2. Fakten und Entitäten können als nicht mehr aktiv markiert werden; sie
    fallen aus allen Prompt-Eingaben und bleiben als Historie sichtbar
    (`TASK-093`).
    3. Die Extraktion schlägt den Verlust von Gegenständen vor: weitergegeben
    oder abgelegt, verbraucht oder zerstört (`TASK-094`).
    4. Szenen-Fakten laufen beim Szenenwechsel ab (`TASK-095`).
    5. Unwichtig gewordene Fakten, Geheimnisse und Gegenstände werden
    regelmäßig aufgeräumt (`TASK-096`).
    6. Weitere Regeln für Gegenstände lassen sich später ergänzen, ohne den
    Aufbau zu ändern.
    7. Die Änderungen sind getestet und in den Techdocs beschrieben.
  - Summary: Die Welt soll nicht mit Kurzlebigem volllaufen: nur wichtige
    Fakten aufnehmen, Überholtes ausblenden, aber zum Nachvollziehen
    behalten.

- `TASK-096` **Unwichtig Gewordenes aufräumen**
  - Uid: 9eb3baf9-3a7f-4f4e-9484-b91f440dad02.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: `TASK-049`.
  - Goal: Fakten, Geheimnisse, Wissen und Gegenstände, die keine Rolle mehr
    spielen, verschwinden regelmäßig aus dem aktiven Spiel und bleiben als
    Verlauf sichtbar.
  - Completion criteria: 1. Im Takt der Zusammenfassung nennt das Modell unter
    den älteren Fakten und Gegenständen, was erledigt, überholt oder belanglos
    ist.
    2. Fakten und Gegenstände merken sich, seit welchem Zug sie dabei sind, und
    haben eine Schonfrist. Feste Regeln schützen gerade Benutztes und
    begrenzen die Menge je Durchgang.
    3. Entferntes fehlt samt Wissen in allen Prompt-Eingaben und steht im
    Verlauf der Welt-Ansicht.
    4. Ein gescheiterter Aufruf kostet nie den Zug.
    5. Passen zu viele Fakten in den Story-Prompt, gewinnen die neuesten.
    6. Die Änderungen sind getestet und in den Techdocs beschrieben.
  - Summary: Das Spiel räumt regelmäßig auf, damit sich nicht alles ansammelt:
    Was erledigt oder belanglos ist, geht nicht mehr an das Modell.

- `TASK-142` **Figur vergisst Wissen durch die Handlung**
  - Uid: a01f503c-b33e-4046-b535-28cb92ec0901.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
  - Created: 2026-12-30.
  - Priority: Prospective.
  - Dependencies: `TASK-049`.
  - Goal: Zeigt die Erzählung, dass eine Figur etwas vergisst, etwa durch
    einen Zauber, endet ihr Wissen in diesem Zug. Der Fakt bleibt in der Welt.
  - Completion criteria: 1. Eine Domänenoperation setzt `forgotten_at`.
    2. Die Extraktion kann Vergessen vorschlagen; die Freigabe prüft und
    speichert es.
    3. Vergessenes Wissen fehlt in den Prompt-Eingaben und erscheint in der
    Welt-Ansicht als vergessen.
  - Summary: Eine Figur kann etwas wirklich vergessen, zum Beispiel durch
    einen Vergessenszauber.

- `STORY-024` **Stabile Welt: alles nur einmal, nichts Unnötiges, Figuren mit festem Kern**
  - Uid: 71d372b7-dd46-4970-af32-30e68d42cf04.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
  - Created: 2026-12-24.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Figuren, Orte und Gegenstände bleiben über das ganze Spiel stabil:
    Jeder Eintrag steht genau einmal in der Welt, Unnötiges wird nicht
    gespeichert, und Figuren haben einen festen Kern, der sich nur langsam
    durch ihre Taten verändert.
  - Completion criteria: 1. Die Extraktion sieht alle aktiven Einträge
    mindestens mit Handle, Name, Art und Aliasen (`TASK-099`).
    2. Ein Zug legt keine Figur und keinen Ort mit dem Namen oder Alias
    eines vorhandenen Eintrags an; für Gegenstände gilt die Besitz-Ausnahme
    aus `story-turn` Regel 4 (`TASK-098`). Zu jedem neuen Eintrag gibt das
    Modell an, ob es ihn schon gibt (`TASK-100`).
    3. Ein einzelner Zug überschreibt die Grundbeschreibung eines Eintrags
    nicht mehr (`TASK-101`).
    4. Offensichtlich Unnötiges und Widersprüchliches verwirft die Freigabe
    nach festen Regeln (`TASK-102`).
    5. In einem neuen Spiel über mindestens 10 Züge mit dem
    Extraktionsmodell des Owners entsteht keine doppelte Figur und kein
    doppelter Ort; doppelte Gegenstände und unnötige Einträge sind gezählt,
    und der Owner hat das Ergebnis bewertet (`TASK-104`).
    6. Figuren haben feste Angaben in eigenen Feldern, die beim Spielstart
    gefüllt werden und die kein Zug ändert (`TASK-105`, `TASK-106`).
    7. Charakterzüge einer Figur verändern sich nachvollziehbar aus ihren
    Taten, nicht durch einen einzelnen Zug (`TASK-107`).
    8. Techdocs und Interface-Docs sind aktualisiert.
  - Summary: Heute taucht dieselbe Lampe sechsmal und jede Hauptfigur doppelt
    auf, und Beschreibungen wechseln jeden Zug. Danach steht alles nur einmal
    in der Welt, und Figuren bleiben sie selbst.

- `TASK-103` **Erlaubte Handles im Antwortschema vorgeben**
  - Uid: 48d8b935-0312-443c-84b9-1ca6e3019a3b.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-24.
  - Priority: Normal.
  - Dependencies: `TASK-055`.
  - Goal: Das Antwortschema lässt dort, wo nur Vorhandenes gemeint sein kann,
    ausschließlich die Handles dieses Aufrufs zu, damit das Modell keine
    unbekannten oder verwechselten Verweise mehr liefern kann.
  - Completion criteria: 1. `removed_links`, `removed_facts`,
    `entity_updates` und `deactivated_entities` nehmen nur Handles der
    passenden Art an.
    2. Entschieden ist, ob Beziehungen und Szene ein eigenes Feld für neue
    Namen bekommen, damit auch dort nur gültige Handles möglich sind.
    3. Geprüft ist, dass LM Studio, Groq und Gemini die Auswahllisten
    annehmen; sonst gilt je Anbieter das heutige Schema.
    4. Die Zahl unbekannter Verweise ist vorher und nachher gemessen.
  - Summary: Das Modell kann nur noch auf Einträge zeigen, die es wirklich
    gibt.

- `TASK-108` **Erzählung führt die genannte Handlung aus**
  - Uid: b8e7c4a0-802f-4877-a307-c6786b040bcc.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-25.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Was der Spieler als Handlung nennt, ist am Ende des Abschnitts
    geschehen. Nennt er einen Weg oder ein Ziel, sind die Figuren dort.
  - Completion criteria: 1. Der Erzähl-Prompt verlangt das in allen
    Prompt-Sets mit demselben Absatz; ein Test prüft es.
    2. Hält etwas die Figuren auf, verlangt der Prompt, dass die Erzählung
    sagt, was es ist.
    3. Die Entscheidungsfreiheit des Spielers bleibt unberührt: Der Absatz
    gilt nur für das, was er selbst genannt hat.
    4. Die Wirkung ist im nächsten Testspiel bewertet (`TASK-104`).
  - Summary: Wenn du schreibst, dass ihr den Raum verlasst, dann seid ihr am
    Ende des Abschnitts auch draußen.

- `TASK-104` **Testspiel spielen und auswerten**
  - Uid: db68d03e-a26a-4426-9659-a269d7c01fdf.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-25.
  - Priority: Important.
  - Dependencies: `TASK-098`, `TASK-099`, `TASK-100`, `TASK-101`,
    `TASK-102`.
  - Goal: Ein neues Spiel zeigt, ob die Welt jetzt stabil bleibt, und
    entscheidet, was noch fehlt.
  - Completion criteria: 1. Der Owner hat mindestens 10 Züge mit leerer
    Datenbank und Logmodus `debug` gespielt und exportiert.
    2. Ausgewertet sind doppelte Einträge, unnötige Einträge, überschriebene
    Beschreibungen, falsche Umleitungen und Dauer je Zug, im Vergleich zum
    Spiel vom 2026-12-24.
    3. Entschieden ist, ob `TASK-097` gebraucht wird und ob `TASK-100` so
    bleibt.
    4. Das Ergebnis steht ohne Story-Text in den Notizen der Story.
  - Summary: Du spielst etwa 10 Züge, danach sehen wir uns gemeinsam an, was
    noch doppelt oder unnötig ist.

- `TASK-107` **Charakterzüge verändern sich langsam aus Taten**
  - Uid: a68495d4-7264-4bcc-be43-4cd0796f8456.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-25.
  - Priority: Normal.
  - Dependencies: `TASK-105`.
  - Goal: Wer nur Schlechtes tut, gilt nicht als toller Mensch: Aus
    gesammelten bedeutenden Taten ändern sich Charakterzüge und Ruf einer
    Figur in größeren Abständen, nicht durch einen einzelnen Zug.
  - Completion criteria: 1. Auslöser und Abstand der Prüfung und die Frage, ob
    der Nutzer bestätigt, sind mit dem Owner entschieden.
    2. Jede Veränderung ist mit den Taten belegt, aus denen sie folgt.
    3. Ein einzelner Zug ändert keinen Charakterzug; ein Test prüft das.
    4. Feste Angaben bleiben unberührt.
    5. Tests und Techdocs sind aktualisiert.
  - Summary: Figuren entwickeln sich durch das, was sie tun, statt jeden Zug
    umgeschrieben zu werden.

- `STORY-026` **Ziele im Spiel erkennen, anzeigen und abschließen**
  - Uid: 36b4f0f2-3d5c-4891-85c3-0d3ded6c760a.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
  - Created: 2026-12-26.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Das Spiel leitet aus der Geschichte eine Hauptquest für die
    Spielerfiguren ab, zeigt sie, berücksichtigt sie beim Erzählen und
    erkennt, wann sie endet. Nebenquests sind vorbereitet.
  - Completion criteria: 1. Mit dem Owner ist entschieden, wie Ziele
    entstehen, sich ändern und enden.
    2. Der Spielstart legt eine Hauptquest an, und Züge schließen sie ab,
    geprüft und freigegeben wie jede andere Änderung der Welt.
    3. Jedes Ziel speichert, welchen Figuren es gehört.
    4. „Ziele“ in der Navigation und das Feld neben der Geschichte zeigen
    offene und beendete Ziele; der Spieler kann eines erneut prüfen lassen,
    aufgeben und wieder öffnen.
    5. Die Erzählung berücksichtigt die offene Hauptquest.
    6. In einem Testspiel hat der Owner bewertet, ob die Hauptquest passt und
    richtig endet.
    7. Der Spieler kann Quests je Spiel ein- und ausschalten.
    8. Tests und Techdocs sind aktualisiert.
  - Summary: Deine Geschichte bekommt eine Hauptquest. Du siehst, worum es
    geht und was schon erledigt ist, und die Erzählung richtet sich danach.
    Wer lieber frei spielt, schaltet Quests aus.

- `TASK-134` **Testspiel mit Hauptquest**
  - Uid: 12fcfb75-8fad-4994-88bf-9afec0c3a62b.
  - Type: Task.
  - Parent: `STORY-026`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: `TASK-131`, `TASK-133`.
  - Goal: Der Owner weiß, ob die Hauptquest mit einem echten Modell taugt.
  - Completion criteria: 1. Der Owner hat mindestens ein Spiel mit Quests gespielt und
    bewertet, ob die Hauptquest zur Geschichte passt und richtig endet.
    2. Die Funde stehen in den Notizen, nötige Nacharbeit ist vorgeschlagen.
  - Summary: Du spielst eine Geschichte mit Hauptquest und sagst, ob sie passt.

- `STORY-027` **Quests schwieriger machen: Versuche können misslingen**
  - Uid: c5fb6a89-3902-4a02-8166-74b10d6b31d1.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Quests sind nicht mehr so schnell erledigt. Ein Versuch, eine Quest
    zu erfüllen, kann mit einer Wahrscheinlichkeit misslingen. Das Spiel
    bestimmt den Ausgang und gibt der Erzählung dafür gezielt den passenden
    Prompt-Baustein mit. Die vorhandenen Quest-Prompts machen die Erfüllung
    insgesamt etwas schwieriger.
  - Completion criteria: 1. Mit dem Owner ist entschieden, wofür gewürfelt
    wird, woran das Spiel einen Versuch erkennt und wie hoch die
    Wahrscheinlichkeit ist.
    2. Den Ausgang bestimmt das Spiel, nicht das Modell; ein Test prüft es.
    3. Für die mit dem Owner festgelegten Ausgänge gibt es je einen eigenen
    Prompt-Baustein, der nur in der passenden Lage im Erzähl-Prompt steht.
    4. Die vorhandenen Quest-Prompts sind auf Schwierigkeit überarbeitet.
    5. Das Verhältnis zu `TASK-108` (die genannte Handlung geschieht) ist
    geklärt, und die Prompts widersprechen sich nicht.
    6. In einem Testspiel hat der Owner bewertet, ob Quests länger tragen,
    ohne zu frustrieren.
    7. Tests und Techdocs sind aktualisiert.
  - Summary: Quests werden schwieriger: Ein Versuch kann schiefgehen, und die
    Geschichte erzählt dann, was dazwischenkommt.

- `STORY-020` **Extraktionsvarianten mit einem Vergleichs-Tool messen**
  - Uid: 6cb8cca1-c548-422d-a14a-13d2b98b6227.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
  - Created: 2026-12-18.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Ein eigenständiges Tool spielt gespeicherte Zug-Extraktionen mit
    mehreren Varianten gegen das lokale Modell nach (V0 heute, V1
    umgedrehte Aufgabe, V2 V1 mit zugeschnittenem Weltausschnitt, V3
    zweistufig mit Register) und schreibt textfreie Benchmarks, damit der
    Owner auf gleicher Eingabe entscheiden kann, welche Variante ins Spiel
    kommt. Befunde aus `TASK-083`.
  - Completion criteria: 1. Das Tool lädt gespeicherte Züge (Erzählung und
    Welt der Basisrevision) und spielt jede Variante mehrfach nach, ohne das
    Spiel oder die Datenbank zu verändern.
    2. Je Lauf entstehen textfreie Benchmarks (Token, Denken, Dauer,
    Ergebnis, Änderungen je Bereich, Übereinstimmung, Domänenprüfung) und
    getrennt davon eine Inhaltsdatei mit Prompts und Antworten.
    3. Ein Report vergleicht die Varianten je Zug und insgesamt.
    4. Der Owner hat auf Basis der Zahlen entschieden; die Entscheidung
    steht in den Notes, und für die Übernahme ins Spiel ist eine eigene
    Task angelegt.
  - Summary: Vergleichs-Tool für Extraktionsvarianten auf gleicher Eingabe,
    damit die Entscheidung für eine schnellere Extraktion auf Zahlen beruht.

- `TASK-137` **Englische Extraktions-Prompts im Vergleichs-Tool messen (V5)**
  - Uid: a47b6858-a497-4540-8418-054cd74f44c7.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-27.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Das Vergleichs-Tool bekommt die Variante V5 (wie V4, nur mit
    englischen Anweisungen), damit der Owner messen kann, ob Englisch die
    Zug-Extraktion mit dem lokalen Modell verbessert. Das Spiel bleibt
    unverändert.
  - Completion criteria: 1. V5 sendet dieselbe Welt, Erzählung und dasselbe
    Schema wie V4 mit englischen Anweisungen; `run` nennt geänderte deutsche
    Quelltexte.
    2. Der Report zählt englisch aussehende Texte je Variante.
    3. `compare` stellt die Vorschläge zweier Varianten zum Lesen gegenüber.
    4. Der Owner hat V4 gegen V5 gemessen und nach der vorab festgelegten
    Regel entschieden; die Entscheidung steht in den Notes.
  - Summary: V5 misst, ob englische Anweisungen die Extraktion verbessern;
    das Werkzeug ist gebaut, deine Messung steht aus.

- `EPIC-005` **Deployment: das Spiel online betreiben**
  - Uid: e4550855-327f-4b73-bd58-46885520f726.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Das Spiel wird online bereitgestellt und dort betrieben.
  - Completion criteria: 1. Das Spiel ist online erreichbar und spielbar.
    2. Bereitstellung und Betrieb sind in den Techdocs beschrieben.
  - Summary: Alles rund um das Online-Stellen und den Betrieb des Spiels.

- `STORY-028` **Spiel online bereitstellen (Deployment)**
  - Uid: 79dd176b-3f3a-4dcc-9cfb-d0966144b299.
  - Type: Story.
  - Parent: `EPIC-005`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Das Spiel läuft außerhalb des eigenen Rechners und ist im Browser
    erreichbar. Vorher ist mit dem Owner geklärt, wo und wie Backend,
    Frontend, Datenbank und Anmeldung betrieben werden.
  - Completion criteria: 1. Für Backend, Frontend, Datenbank und Anmeldung
    steht je die Entscheidung in den Notes: wo, wie und mit welchen Kosten.
    2. Die weiteren Themen aus den Notes (Modelle, Adressen, Geheimnisse,
    Ablauf, Sicherung, Zugang) sind entschieden oder ausdrücklich
    zurückgestellt.
    3. Das Spiel ist online erreichbar; Anmeldung, neues Spiel und ein Zug
    funktionieren dort.
    4. Online gelten keine Entwicklungs-Secrets und Testnutzer, und das Log
    läuft im Modus `prod`.
    5. Der Weg zur Bereitstellung steht in den Techdocs.
  - Summary: Das Spiel soll online laufen; zuerst wird geklärt, wo und wie
    jeder Teil betrieben wird.

- `TASK-145` **Online-Datenbank bei Neon einrichten**
  - Uid: 37a296b6-eff8-4948-99ef-8f4af83da278.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Online-Datenbank liegt bei Neon, in derselben Gegend wie das
    Backend, und das Backend kann sie nutzen.
  - Completion criteria: 1. Projekt und Datenbank sind bei Neon angelegt, mit
    der Postgres-Version wie lokal (16) und einer Region passend zum Backend.
    2. Das Backend läuft gegen diese Datenbank und wendet die Migrationen an.
    3. Die Verbindungsadresse steht nur als Geheimnis beim Betrieb, nicht im
    Repository.
    4. Die Schritte und die Grenzen des Tarifs stehen in den Techdocs.
  - Summary: Die Datenbank für online; das Anlegen bei Neon machst du selbst.

- `TASK-146` **Backend auf Render bereitstellen (Gratis-Tarif)**
  - Uid: d4e81f54-35a3-47ed-983e-e06bb37c59b4.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: `TASK-143`, `TASK-145`.
  - Goal: Das Backend läuft bei Render im Gratis-Tarif mit der
    Online-Datenbank und den Online-Einstellungen.
  - Completion criteria: 1. Der Dienst wird aus `Backend/Dockerfile` gebaut
    und `GET /health` antwortet.
    2. Geheimnisse und Online-Konfiguration liegen nur bei Render; das Log
    läuft zunächst im Modus `debug`; `prod`
    folgt vor Abschluss der Story.
    3. Backend und Datenbank liegen in passenden Regionen.
    4. Der Owner hat bewertet, ob die Aufweckzeit stört oder auf Starter
    gewechselt wird.
    5. Alle Modellaufgaben nutzen online Gemini; der API-Key liegt nur bei
    Render.
    6. Auto-Deploy ist aus; bereitgestellt wird von Hand.
    7. Die Schritte stehen in den Techdocs.
  - Summary: Das Backend geht zuerst kostenlos online; umsteigen kannst du
    jederzeit.

- `TASK-147` **Eigene Domain einrichten**
  - Uid: 048080b0-f81d-4e4b-a7cd-5afc97c4b15d.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: `TASK-146`.
  - Goal: Das Spiel ist von Anfang an mit HTTPS unter `<Frontend-Domain>`
    erreichbar, das Backend unter `<Backend-Domain>`.
  - Completion criteria: 1. Für beide Adressen sind die DNS-Einträge
    gesetzt und die Zertifikate ausgestellt.
    2. Die Adressen in den Einstellungen von Backend und Frontend und die
    Rückkehradressen in Auth0 passen dazu.
    3. Anmelden und Abmelden funktionieren unter der Domain.
    4. Die Schritte stehen in den Techdocs.
  - Summary: Eigene Adresse fürs Spiel; Kauf und DNS-Einträge machst du
    selbst.

- `TASK-148` **Frontend als Render Static Site bereitstellen**
  - Uid: a7b54479-8f5f-47a1-968a-ea2f861cf1eb.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: `TASK-146`.
  - Goal: Das Frontend ist als gebaute Static Site bei Render online und
    spricht mit dem Backend unter `<Backend-Domain>`.
  - Completion criteria: 1. Die Static Site wird aus `Frontend-Web` gebaut,
    mit `VITE_API_BASE_URL` auf das Backend.
    2. Direkt aufgerufene Unterseiten laden.
    3. Auto-Deploy ist aus; bereitgestellt wird von Hand.
    4. Die Schritte stehen in den Techdocs.
  - Summary: Die Oberfläche geht online.

- `TASK-149` **Szenenbilder wählen: aus, Button, alle x Züge oder beides**
  - Uid: 04458456-c2a2-4454-b891-e12869c5d9ba.
  - Type: Task.
  - Parent: `STORY-028`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Der Admin stellt in den Einstellungen ein, wie Szenenbilder
    entstehen: gar nicht, nur per Button, nur automatisch alle x Züge oder
    beides. Online startet das Spiel ohne Bilder und ohne Button.
  - Completion criteria: 1. In den Einstellungen sind die vier Zustände
    wählbar; die Wahl wirkt ohne Neustart.
    2. Der Button zum Erzeugen ist nur sichtbar, wenn er eingeschaltet ist,
    und das Backend lehnt die Erzeugung per Button sonst ab.
    3. Automatisch entsteht nur ein Bild, wenn die Automatik eingeschaltet
    ist.
    4. Bei „aus“ entsteht kein Bild; vorhandene Bilder bleiben sichtbar.
    5. Eine bestehende Installation verhält sich nach dem Update wie vorher.
    6. Tests und Techdocs sind aktualisiert.
  - Summary: Du entscheidest in den Einstellungen, ob und wie Bilder
    entstehen; online startest du ohne.

- `EPIC-006` **App: das Spiel als App spielen**
  - Uid: b5caa036-10c3-4fd6-9719-40961423092d.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-12-31.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Man kann das Spiel über eine eigene App spielen.
  - Completion criteria: 1. Die App lässt sich auf den Zielgeräten
    installieren und starten.
    2. In der App funktionieren Anmeldung, neues Spiel und ein Zug.
    3. Bau und Verteilung der App sind in den Techdocs beschrieben.
  - Summary: Für Android gibt es eine eigene App als Datei zum Installieren.
    Web-App und iPhone ruhen vorerst.

- `STORY-031` **Android-App als APK**
  - Uid: 3553327f-13fd-4336-86a9-5e378a1f79cc.
  - Type: Story.
  - Parent: `EPIC-006`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Bekannte installieren auf Android-Handy oder -Tablet eine APK ohne
    Store und spielen darin mit einer eigenen, darauf zugeschnittenen
    Oberfläche am vorhandenen Backend.
  - Completion criteria: 1. Auf einem echten Handy und einem Tablet oder
    Tablet-Emulator funktionieren Anmelden, neues Spiel, ein Zug und Abmelden.
    2. Die Ansichten entsprechen dem bestätigten Entwurf in `apk/design/`.
    3. Nach dem ersten Anmelden genügt der Fingerabdruck oder die
    Gerätesperre; erst nach 90 Tagen ohne Nutzung ist eine neue Anmeldung
    nötig.
    4. Die Website verhält sich wie vorher.
    5. Eine signierte APK besteht `apksigner verify`, ist als Update über eine
    ältere Version installierbar und dem Owner übergeben.
    6. Bau, Schlüssel, Weitergabe und Installation sind beschrieben.
  - Summary: Eine richtige Android-App fürs Spiel, mit Blasen wie in einem
    Messenger und Anmeldung per Fingerabdruck.
- `TASK-151` **Anmeldung der App im Backend**
  - Uid: 64a0e2f7-98e8-4090-930a-6c572b873ce7.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Das Backend meldet die App mit Rücksprung und Einmal-Code an und
    gibt ihr eine Sitzung, die 90 Tage ab der letzten Nutzung gilt.
  - Completion criteria: 1. Tests belegen Rücksprung in die App, Tausch des
    Codes und Zugriff mit der Kopfzeile `Authorization`.
    2. Ein Code gilt einmal, kurz und nur mit dem passenden Geheimnis.
    3. Sitzungen der App enden nach 90 Tagen ohne Nutzung und haben keine
    Admin-Rechte.
    4. Alle bestehenden Tests zur Anmeldung der Website bleiben unverändert
    grün.
- `TASK-152` **Spielablauf der Website für die App nutzbar machen**
  - Uid: 7ee04e8f-8f2c-403b-8285-bd7c7305a2ce.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Spielablauf und API-Zugriff liegen so, dass App und Website sie
    gemeinsam nutzen können.
  - Completion criteria: 1. Die in der Spec genannten Teile liegen in
    `features/`, ohne Abhängigkeit von Bildschirmen oder dem Store der
    Website.
    2. Adresse und Sitzung des API-Zugriffs sind einstellbar.
    3. Die Website verhält sich gleich; bestehende Tests sind nur an neue
    Pfade angepasst.
- `TASK-153` **App-Gerüst mit Anmeldung**
  - Uid: 4ccc486f-8422-4b71-8153-2a5cdaccc39d.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-151`, `TASK-152`.
  - Goal: Eine installierbare App mit eigener Oberfläche, in der man sich
    an- und abmeldet.
  - Completion criteria: 1. Eine Debug-APK lässt sich bauen und auf einem
    Gerät oder Emulator starten.
    2. Anmelden im Browserfenster über der App führt zurück in die App; nach
    Neustart bleibt man angemeldet; Abmelden geht.
    3. Typen, Lint und Tests der App laufen in der automatischen Prüfung.
    4. Die bisherige Hülle lässt sich weiter bauen.
- `TASK-154` **Entsperren per Fingerabdruck**
  - Uid: 9455be6d-d26a-4f64-a01b-a72e91976de9.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-153`.
  - Goal: Die gespeicherte Anmeldung wird per Fingerabdruck oder
    Gerätesperre freigegeben.
  - Completion criteria: 1. Nach einem Neustart und nach 15 Minuten im
    Hintergrund verlangt die App Fingerabdruck oder Gerätesperre.
    2. Ohne Freigabe lässt sich die Sitzung auf dem Gerät nicht
    entschlüsseln (ab Android 11 mit Gerätesperre).
    3. Abbruch, entfernte Gerätesperre und „Mit Passwort anmelden“ führen zu
    einem nutzbaren Zustand.
    4. Der Owner hat Anmelden und Entsperren mit einer Test-APK auf seinem
    Gerät bestätigt.
- `TASK-155` **Bibliothek und Spielen**
  - Uid: e882a6cc-12ac-4469-be5b-d0cc9787cf97.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-154`.
  - Summary: Liste der Geschichten und das eigentliche Spielen in der
    Android-App.
  - Goal: Man wählt in der App eine Geschichte und spielt sie im Verlauf mit
    Blasen.
  - Completion criteria: 1. Bibliothek und Verlauf entsprechen dem Entwurf.
    2. Handlung absenden, „Weiter“, Vorschläge, „Ab hier neu erzählen“ und
    Szenenbilder funktionieren wie auf der Website.
    3. Das Eingabefeld wächst bis sechs Zeilen und bleibt bei offener
    Tastatur sichtbar.
    4. Ein laufender Zug und ein Fehler werden nach Wechsel der App richtig
    angezeigt.
- `TASK-156` **Neues Spiel in der App**
  - Uid: 5ef3709c-e5d2-4470-af60-7f85865afe62.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-155`.
  - Summary: In der Android-App eine neue Geschichte anlegen.
  - Goal: Man legt in der App eine neue Geschichte in vier Schritten an.
  - Completion criteria: 1. Die vier Schritte entsprechen dem Entwurf und
    bieten alle Angaben der Website.
    2. Ein Vorschlag lässt sich anpassen, neu erzeugen und als Geschichte
    beginnen.
    3. Die Zurück-Taste führt einen Schritt zurück, ohne Eingaben zu
    verlieren.
- `TASK-157` **Welt in der App**
  - Uid: 585f9cee-c4d3-42d7-b96d-99982ca3fae9.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-155`.
  - Summary: Figuren, Orte, Dinge und Fakten in der Android-App ansehen und Figuren bearbeiten.
  - Goal: Man sieht und bearbeitet in der App, was das Spiel über die Welt
    weiß.
  - Completion criteria: 1. Figuren, Orte, Dinge und Fakten samt
    Detailseiten zeigen dieselben Angaben wie die Website.
    2. Figuren lassen sich bearbeiten wie auf der Website.
- `TASK-158` **Ziele, Chronik und Story-Einstellungen in der App**
  - Uid: 042f0290-078e-4f24-8ed8-e99eee374522.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-155`.
  - Summary: Ziele, Chronik und Einstellungen der Geschichte in der Android-App.
  - Goal: Man verfolgt in der App Ziele und Chronik und stellt die
    Erzählweise ein.
  - Completion criteria: 1. Die drei Seiten entsprechen dem Entwurf und
    bieten alle Funktionen der Website, auch Etappen, „Zählt nicht“ und eine
    neue Hauptquest.
    2. Sind Quests aus, fehlt die Seite „Ziele“.
- `TASK-159` **Ansicht für Tablets**
  - Uid: a07a0e65-2879-424d-a3bc-20de3ec10bd8.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-156`, `TASK-157`, `TASK-158`.
  - Summary: Auf dem Tablet stehen Geschichte und gewählte Seite der App
    nebeneinander.
  - Goal: Auf dem Tablet nutzt die App die Breite mit Leiste links und zwei
    Spalten.
  - Completion criteria: 1. Im Querformat stehen Geschichte und die gewählte
    Seite nebeneinander, wie im Entwurf.
    2. Alle Ansichten sind bei 600, 800 und 1280 Pixeln Breite ohne
    seitliches Schieben bedienbar.
    3. Drehen des Geräts verliert keine Eingabe.
- `TASK-160` **App ausliefern und alte Hülle ablösen**
  - Uid: 0d294b19-813b-47a9-8bb3-aa4cb67b276e.
  - Type: Task.
  - Parent: `STORY-031`.
  - Required for parent: Yes.
  - Status: In progress.
  - Created: 2027-01-01.
  - Priority: Important.
  - Dependencies: `TASK-159`.
  - Summary: Die neue App wird mit dem Starter gebaut, ist insgesamt geprüft
    und dokumentiert; es fehlt der Test am Gerät.
  - Goal: Die neue App ersetzt die Hülle im Bauablauf und ist für Bekannte
    fertig.
  - Completion criteria: 1. `./story-starter apk` baut die neue App,
    signiert und als Update installierbar.
    2. Die alte Hülle ist entfernt.
    3. Techdocs, Installationsanleitung und Prüfliste beschreiben die neue
    App.
    4. Die Prüfliste ist auf einem echten Gerät durchlaufen.

- `STORY-029` **Web-App installieren und anmelden**
  - Uid: 0f4b3c16-1c44-47ba-964f-ccd1662e8434.
  - Type: Story.
  - Parent: `EPIC-006`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2027-01-01.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Bekannte installieren das Spiel ohne Store über einen Link auf
    iPhone oder Android und melden sich in der installierten App an.
  - Completion criteria: 1. Auf iPhone und Android lässt sich das Spiel zum
    Startbildschirm hinzufügen und startet mit eigenem Symbol und Namen in
    einem eigenen Fenster ohne Browserleiste.
    2. Anmelden und Abmelden funktionieren in der installierten App auf
    beiden Systemen.
    3. Eine kurze Anleitung zum Installieren für Bekannte liegt vor.
    4. Die Techdocs beschreiben die Web-App und ihre Weitergabe.
  - Summary: Das Spiel wird per Link auf dem Handy installierbar, mit
    funktionierender Anmeldung.

- `STORY-030` **Spiel auf dem Handy gut bedienen**
  - Uid: 587dd9ca-a2a0-4717-84f7-26a641693506.
  - Type: Story.
  - Parent: `EPIC-006`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2027-01-01.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Spielansicht, neues Spiel und Bibliothek sind auf iPhone und
    Android gut bedienbar. Die Admin-Einstellungen gehören nicht dazu.
  - Completion criteria: 1. Spielansicht, neues Spiel und Bibliothek passen
    auf einen Handybildschirm, ohne seitliches Schieben, und alle Funktionen
    sind per Finger erreichbar.
    2. Die Bildschirmtastatur verdeckt die Eingabe nicht.
    3. Notch und untere Leiste verdecken nichts.
    4. Der Owner hat es auf einem iPhone und einem Android-Gerät geprüft.
  - Summary: Das Spielen soll sich auf dem Handy gut anfühlen; die
    Admin-Einstellungen bleiben außen vor.
