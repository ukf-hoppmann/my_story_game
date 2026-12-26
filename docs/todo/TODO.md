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
  - Status: Open.
  - Created: 2026-10-14.
  - Area: WorldState-Extraktion und Story-Workflow.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Wissenseinträge (wer erfährt welchen Fakt in welchem Zug),
    Vergessen und die Sichtbarkeit von Fakten werden bei Initialisierung und
    Storyzug tatsächlich befüllt, statt nur im Modell zu existieren.
  - Completion criteria: 1. Initial- und Turn-Extraktion erzeugen
    GrantKnowledge-Operationen mit learned_at = Zugnummer. 2. Es gibt eine
    Domänenoperation zum Vergessen, die forgotten_at setzt, und die
    Extraktion kann sie vorschlagen. 3. Neue Fakten erhalten eine von der
    Extraktion bestimmte Sichtbarkeit (public, player_known, actor_known mit
    actor_id, director_only) statt pauschal public. 4. Tests decken Freigabe
    und Persistenz der drei Punkte ab.
  - Summary: Heute legt niemand Wissenseinträge an, Vergessen gibt es nicht,
    und alle Fakten sind öffentlich. Die neue Welt-Ansicht kann Wissen und
    Sichtbarkeit erst sinnvoll zeigen, wenn das Backend sie befüllt.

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
  - Area: API und Web-Frontend (Play).
  - Priority: Important.
  - Dependencies: None.
  - Goal: `GameStateModel`/`StoryStateModel.turns`
    ([state.py:36-37](Backend/src/story_game/api/schemas/state.py:36))
    liefert aktuell bei jedem Laden des Zustands (initiales `GET
    /api/v1/runs/{run_id}` sowie das im `TurnResultModel` eingebettete
    `state` nach `POST /api/v1/runs/{run_id}/turns`,
    [runs.py:134-148](Backend/src/story_game/api/schemas/runs.py:134)) die
    vollständige Turn-Liste seit Spielbeginn. Das soll durch dynamisches
    Nachladen ersetzt werden: standardmäßig nur die letzten N Turns (z. B.
    3), mit einer Möglichkeit für die Play-Chronik-Ansicht
    ([Play.tsx](Frontend-Web/src/routes/Play/Play.tsx)), beim Scrollen
    ältere Turns zusätzlich nachzuladen. Zu klären ist außerdem, ob `POST
    .../turns` weiterhin den vollständigen `state` zurückgeben soll oder nur
    noch Erfolg/Fehler meldet, woraufhin das Frontend den (dann paginierten)
    Zustand separat über den GET-Pfad nachlädt — das würde das Nachladen
    beim Scrollen und das initiale Laden auf denselben Mechanismus
    vereinheitlichen, ändert aber das bestehende `TurnResultModel`-Vertrag
    und dessen Konsumenten.
  - Completion criteria: Entschieden und dokumentiert ist, (1) ob und wie
    ein Turn-Pagination-Parameter am GET-Endpunkt aussieht (Cursor oder
    Offset, Seitengröße, Sortierrichtung), (2) ob `POST .../turns` weiterhin
    den vollständigen `state` liefert oder auf Erfolg/Fehler reduziert wird,
    und (3) wie das mit der bereits abschnittsweisen `story.summaries`-Kette
    aus `TASK-032` zusammenspielt (Zusammenfassungsabschnitte sind bereits
    kompakt und müssten von einer Turn-Pagination nicht zwingend betroffen
    sein). Nach Umsetzung: Ein Laden des Zustands überträgt nicht mehr
    sämtliche Turns seit Spielbeginn; die Play-Chronik kann ältere Turns bei
    Bedarf nachladen (z. B. beim Scrollen ans obere Ende); bestehende
    Turn-Reihenfolge und lückenlose Sequenznummern bleiben für den Client
    nachvollziehbar. Tests belegen Pagination-Verhalten (Grenzen,
    leere/kurze Chronik, Nachladen) sowohl API- als auch frontendseitig.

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

- `TASK-018` **Verdecktes Wissen im Story-Prompt kennzeichnen**
  - Uid: 18537bcb-be2d-470b-b2a4-3b4673705d5d.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-08-17.
  - Area: Story-Workflow und Promptgestaltung.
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

- `TASK-037` **Strikte JSON-Schema-Ausgabe der Erzähl-Calls live gegen alle drei Provider verifizieren**
  - Uid: 1c1a96d9-7629-4d29-852b-0bc833405ace.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-09-21.
  - Area: Story-Workflow und LLM-Integration.
  - Priority: Important.
  - Dependencies: `TASK-033`.
  - Goal: `TASK-033` hat `story_generation` und `story_initialization` von
    Fließtext auf striktes `response_format.json_schema` umgestellt
    ([narration_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/narration_wire.py),
    [story_generation_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/story_generation_wire.py),
    [story_initialization_wire.py](Backend/src/story_game/infrastructure/llm/openai_compatible/story_initialization_wire.py)).
    Verifiziert wurde das bisher ausschließlich mit Mocks und Doubles — ob
    LM Studio (`openai_compatible`), Gemini und Groq das strikte Schema real
    zuverlässig einhalten, ist offen. Gerade bei Groq und Gemini ist die
    Schema-Treue erfahrungsgemäß das Risiko, und ein Verstoß träfe jeden
    Zug, nicht nur Randfälle.
  - Completion criteria: Für alle drei Provider ist mit echten Aufrufen
    belegt, dass Erzählung und `continuation_options` schemakonform
    zurückkommen; abweichendes Verhalten je Provider ist dokumentiert und,
    wo nötig, im jeweiligen Wire behandelt (z. B. Fallback oder
    provider-spezifische Schema-Formulierung). Die Live-Prüfung ist als
    ausführbarer, standardmäßig übersprungener Test hinterlegt, analog zu
    den bestehenden `--run-lmstudio-live`-Tests.

- `TASK-028` **Repetition-Loop und Entitäts-Relevanz bei der Initial-Extraction beheben**
  - Uid: 57390a71-da8f-40d6-a3f1-700698f84a18.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-08-18.
  - Area: LLM-Integration, Initial-Extraction (Prompt und Sampling).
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

- `TASK-042` **Unbekannte Referenzen im Turn-Approval sauber behandeln (Übergangslösung ersetzen)**
  - Uid: 6b95f867-3117-4f9d-a0a0-6815abfedfcf.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-10-04.
  - Area: Story-Workflow und LLM-Integration.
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

- `EPIC-001` **Storygame-Datenmodell neu implementieren**
  - Uid: 90dc3881-f82f-4c37-bf75-b463bee1a88a.
  - Type: Epic.
  - Status: In progress.
  - Created: 2026-08-04.
  - Area: Domainmodell, Persistenz und API.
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

- `TASK-026` **Automatischen Review der Änderungsvorschläge einführen**
  - Uid: a8b5f985-59d4-4591-b142-16bba7941397.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-08-17.
  - Area: Story-Workflow und Diagnose.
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

- `TASK-031` **Gegenstände im Wizard-Review einer Figur zuordnen können**
  - Uid: df1cf00a-e9ff-4062-9bdb-04209b75b753.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-09-14.
  - Area: Web-Frontend (Wizard), API und Domainmodell.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Im Review-Schritt des Wizards kann ein vorgeschlagener Gegenstand
    aktuell nur entfernt werden
    ([Wizard.tsx:533-557](Frontend-Web/src/routes/Wizard/Wizard.tsx:533),
    `ItemDecisionState` in
    [wizardSlice.ts:24](Frontend-Web/src/features/wizard/wizardSlice.ts:24)
    kennt nur `removed`; ebenso serverseitig `ItemDecision` in
    [confirm_game_run_proposal.py:49](Backend/src/story_game/application/confirm_game_run_proposal.py:49)).
    Stattdessen soll jeder Gegenstand bei der Erstellung frei einer
    beliebigen vorgeschlagenen Figur (Spieler oder NPC) zugeordnet werden
    können, analog zur bestehenden Spieler/NPC-Rollenwahl bei Figuren
    ([Wizard.tsx:501-527](Frontend-Web/src/routes/Wizard/Wizard.tsx:501)).
    Zusätzlich wird eine neue Warnung eingeführt, wenn ein Gegenstand noch
    keiner Figur zugeordnet ist — diese Warnung darf frühestens erscheinen,
    nachdem der Nutzer die Rollenwahl der Figuren (Spieler/NPC)
    abgeschlossen hat, nicht schon vorher (z. B. nicht sofort beim Laden des
    Vorschlags oder während die Figuren noch unentschieden sind). -
    Ergänzung (2026-09-17): Ein Sonderfall der Zuordenbarkeit ist bislang
    nicht abgedeckt: Der Spielercharakter existiert als eigene
    vorgeschlagene Figur nur, wenn er im Story-Text explizit genannt/erwähnt
    wurde; wurde er nicht explizit genannt, gibt es zum Zeitpunkt des
    Reviews noch keine Figur-Entity für den Spieler, der ein Gegenstand
    zugeordnet werden könnte. Ohne Sonderbehandlung würde ein Gegenstand,
    der eigentlich dem Spieler gehören soll, in diesem Fall zwangsläufig
    unzugeordnet bleiben (und die neue Warnung auslösen), obwohl der Nutzer
    inhaltlich weiß, wem er gehört. Zu klären: ob/wie eine
    "Spieler"-Zuordnungsoption auch dann angeboten wird, wenn (noch) keine
    explizite Spielerfigur im Vorschlag existiert (z. B. durch implizites
    Anlegen der Spielerfigur bei Bedarf, oder durch eine generische "gehört
    dem Spieler"-Option unabhängig von der Figurenliste).
  - Completion criteria: `ItemDecision` (Frontend und Backend) trägt
    zusätzlich zu `removed` eine optionale Besitzer-Entity-ID; die Wizard-UI
    bietet pro Gegenstand eine Auswahl aus den nicht entfernten Figuren,
    analog zu den Chips der Charakter-Zuordnung. `ConfirmGameRunProposal`
    übernimmt die gewählte Zuordnung als `POSSESSES`-Beziehung im
    persistierten WorldState (siehe `RelationKind.POSSESSES` in
    [value_objects.py:88](Backend/src/story_game/domain/value_objects.py:88));
    eine fehlende Zuordnung bleibt zulässig (Gegenstand ohne Besitzer bleibt
    möglich), löst aber die neue Warnung aus. Die Warnung erscheint
    nachweislich (Test) nicht, solange noch nicht jede Figur eine
    Spieler/NPC-Rolle zugewiesen bekommen hat, und erscheint danach für
    jeden noch nicht zugeordneten Gegenstand. Tests belegen Zuordnung,
    Warnung-Timing und die Übernahme der Besitzbeziehung im WorldState.
    Zusätzlich entschieden und getestet: Eine Zuordnung zum Spieler ist auch
    dann möglich, wenn der Spielercharakter im Vorschlag nicht als explizit
    genannte Figur vorkommt (kein Gegenstand bleibt allein aus diesem Grund
    zwangsweise unzugeordnet).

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

- `TASK-052` **Cloud-Test des Harness (Testeintrag, darf beendet werden)**
  - Uid: e330a499-4821-49c5-bd52-3da5bd62f039.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-10-22.
  - Area: Betrieb und Diagnose.
  - Priority: Prospective.
  - Dependencies: None.
  - Goal: Der Eintrag dient als Nachweis, dass ein in der Cloud angelegter
    Backlog-Eintrag nach dem Zusammenführen im ToDo-Viewer ankommt.
  - Completion criteria: 1. Der Eintrag erscheint nach Pull und Sync im
    ToDo-Viewer mit Label und Uid. 2. Der Eintrag darf danach beendet
    werden.
  - Summary: Testeintrag aus einer Cloud-Sitzung, um den Weg von der Cloud
    in den ToDo-Viewer zu belegen. Er hat keinen fachlichen Inhalt.

- `TASK-054` **Ablage der Frontend-Tests klären**
  - Uid: 2bc66fa4-865d-421d-88ab-a384793a406f.
  - Type: Task.
  - Parent: None.
  - Status: Open.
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

- `TASK-055` **Spezialisierte WorldState-Extraktion (mehrere fokussierte Aufrufe) prüfen**
  - Uid: 8f7aebfc-daed-4ffb-b93e-a2da998601b1.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: In progress.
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
- `STORY-018` **Bildmodell, LoRAs und Bildprompt vom Admin steuern**
  - Uid: 5274fbbf-f1c9-4009-9998-5e55d28c1e04.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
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

- `TASK-071` **Katalogeinträge archivieren, wiederherstellen und löschen (Bildmodelle und LoRAs)**
  - Uid: 40300613-45f0-4944-b58c-e92cab69cf2f.
  - Type: Task.
  - Parent: `STORY-018`.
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
  - Parent: `STORY-018`.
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

- `STORY-019` **Extraktionsfehler im Debug-Modus gezielt auswerten**
  - Uid: a99b514f-9c9d-4ea5-86b0-bfff5756bc9b.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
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
    4. `tools/llm_log_report` fasst Ablehnungscodes, Ref-Formen und
    Zug-Ergebnisse zusammen.
    5. Das prod-Log enthält keine Story-Inhalte mehr (z. B. Ref-Werte).
    6. Technikdoku `docs/techdocs/operations/logging.md` beschreibt beide
    Dateien und ihre Felder.
  - Summary: Damit wir sehen, warum die Welt-Extraktion so oft scheitert,
    schreibt der Debug-Modus ein ausführliches, aber textfreies
    Analyse-Log plus eine getrennte Datei mit Prompts und Antworten.

- `TASK-078` **Ablauf je Zug loggen und Auswertung erweitern**
  - Uid: e757c08c-d86e-44e3-adcf-a8cc2e0c3ff1.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-079` **Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen**
  - Uid: 81110d37-0026-4665-9359-33631f20add3.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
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
    `story.base`) auffällt und überarbeitet werden muss. Zuerst das
    Weltwissen: Das Modell erfährt heute nicht, wer die Spielerfigur ist,
    und kann Verborgenes nicht von Bekanntem unterscheiden.
  - Completion criteria: 1. Die gesammelten Punkte sind bewertet und
    entweder umgesetzt oder als eigene Items ausgegliedert.
    2. Der Story-Prompt benennt die Spielerfigur ausdrücklich und bindet
    `[user_prompt]` an sie.
    3. Der Story-Prompt trennt Wissen der Spielerfigur von verborgenem Wissen.
    4. Die Änderungen sind getestet und in den Techdocs beschrieben.
  - Summary: Sammel-Task für Mängel am Story-Prompt; Befunde: Die
    Spielerfigur wird im Prompt nicht benannt, Sichtbarkeit fehlt, und die
    Story wird mit der Zeit konfus und schreibt unsinnige Sätze.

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

- `TASK-083` **Extraktion zuverlässiger machen: Befunde sammeln und Lösung planen**
  - Uid: a2e82c95-6417-401e-b50c-af37b8639d42.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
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

- `STORY-020` **Extraktionsvarianten mit einem Vergleichs-Tool messen**
  - Uid: 6cb8cca1-c548-422d-a14a-13d2b98b6227.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Open.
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
    5. Eine Figur kann Wissen vergessen (`TASK-096`).
    6. Weitere Regeln für Gegenstände lassen sich später ergänzen, ohne den
    Aufbau zu ändern.
    7. Die Änderungen sind getestet und in den Techdocs beschrieben.
  - Summary: Die Welt soll nicht mit Kurzlebigem volllaufen: nur wichtige
    Fakten aufnehmen, Überholtes ausblenden, aber zum Nachvollziehen
    behalten.

- `TASK-092` **Zweck von Fakten festlegen und Extraktions-Prompt schärfen**
  - Uid: 1855070c-f8be-410f-8d26-bff7782d564d.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: In progress.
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

- `TASK-096` **Wissen einer Figur vergessen**
  - Uid: 9eb3baf9-3a7f-4f4e-9484-b91f440dad02.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: `TASK-049`.
  - Goal: Eine Figur kann Wissen wieder vergessen: Der Wissenseintrag
    erhält `forgotten_at` mit der Zugnummer, bleibt erhalten und zählt nicht
    mehr als aktuelles Wissen der Figur.
  - Completion criteria: 1. Eine Domänenoperation setzt `forgotten_at`.
    2. Die Extraktion kann Vergessen vorschlagen; die Freigabe prüft und
    speichert es.
    3. Vergessenes Wissen fehlt in den Prompt-Eingaben und erscheint in der
    Welt-Ansicht als vergessen.
    4. Die Abgrenzung zu Kriterium 2 von `TASK-049` ist geklärt.
  - Summary: Figuren können Dinge vergessen; setzt voraus, dass Wissen
    überhaupt erfasst wird.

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

- `TASK-097` **Vergleichs-Tool: Dubletten, neue Entitäten und neue Fakten je Zug zählen**
  - Uid: fa3b8dd1-b6ce-4b0c-954d-d9cf418a6ed2.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: No.
  - Status: Open.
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

- `TASK-098` **Namenssperre in der Freigabe und Aliase nur ergänzen**
  - Uid: 6c30598a-2b18-429d-8497-0988503d4611.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-099` **Weltausschnitt der Extraktion nach der Erzählung bilden, mit Register aller Einträge**
  - Uid: a43e22f6-3a3a-453a-9081-32dbf12f7cc6.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-100` **Extraktion fragt je neuer Entität, ob es sie schon gibt**
  - Uid: 42e95c4c-84ad-438d-8e0e-e3bc052bd29d.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `NEW-handlung-ausfuehren` **Erzählung führt die genannte Handlung aus**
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

- `NEW-schauplatzwechsel` **Schauplatzwechsel erkennen und Figuren mitnehmen**
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `NEW-gegenstaende-einordnen` **Nur eigenständige Gegenstände speichern**
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `NEW-zustaende-vergleichen` **Zustände nicht doppelt speichern**
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-105` **Fester Steckbrief: eigene Felder für Figuren**
  - Uid: 19f4cceb-1650-4b6f-b52f-efe00ca91e2c.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-106` **Steckbrief beim Spielstart und für neue Figuren füllen**
  - Uid: ab4e3247-9927-4e29-96c3-f7150afaf667.
  - Type: Task.
  - Parent: `STORY-024`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `NEW-audit` **Audit: Befunde zu Architektur, Modularität und Duplikaten beheben**
  - Type: Story.
  - Parent: None.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die Befunde aus dem Audit vom 25.12.2026 sind abgearbeitet: Code
    steht nur einmal da, Bausteine bleiben klein und austauschbar, und die
    Architekturregeln werden dort geprüft, wo sie gelten.
  - Completion criteria: 1. Provider-Adapter und Verlaufsliste gibt es nur
    noch einmal (`NEW-audit-provider-adapter`, `NEW-audit-verlaufsliste`).
    2. Die Freigabe der Weltänderungen und die Play-Ansicht bestehen aus
    eigenständigen, einzeln getesteten Teilen (`NEW-audit-weltfreigabe`,
    `NEW-audit-play-aufteilen`).
    3. Zugriff, Verdrahtung und der Zeitpunkt der Zusammenfassung stehen je an
    der Stelle, die die Architektur vorsieht (`NEW-audit-zugriffspruefung`,
    `NEW-audit-verdrahtung`, `NEW-audit-zusammenfassungs-policy`).
    4. Die Regeln decken die geregelten Dateien und das Frontend ab und werden
    automatisch geprüft (`NEW-audit-scope-pfade`, `NEW-audit-frontend-regeln`,
    `NEW-audit-architekturtests`, `NEW-audit-typpruefung`, `NEW-audit-ci`).
    5. Das Verhalten der Anwendung ist unverändert, außer der zusätzlichen
    Zugriffsprüfung; alle Tests einschließlich PostgreSQL sind grün.
    6. Die Messungen aus den Notizen sind wiederholt, und die neuen Werte
    stehen daneben.
  - Summary: Der Aufbau ist im Kern gut. Diese Story räumt die Stellen auf, an
    denen Code kopiert, zu groß geworden oder nicht durch Regeln geschützt
    ist.

- `NEW-audit-provider-adapter` **Provider-Adapter zu einem Satz für alle Anbieter zusammenlegen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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
  - Summary: Derselbe Code steht dreimal da, einmal je Modell-Anbieter. Danach
    gibt es ihn einmal, und ein neuer Anbieter ist schnell ergänzt.

- `NEW-audit-scope-pfade` **Scope-Pfade an die Dateien anpassen, die sie regeln**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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
  - Summary: Die Regeln für die Weltfreigabe werden ausgerechnet bei der Datei
    nicht verlangt, die am häufigsten geändert wird. Das wird geschlossen.

- `NEW-audit-weltfreigabe` **Freigabe der Weltänderungen in eigene Schritte teilen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `NEW-audit-scope-pfade`.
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
  - Summary: Die Datei, die Änderungen an der Welt prüft, wächst mit jeder
    Regel und wird unübersichtlich. Sie wird in klare Schritte geteilt, das
    Verhalten bleibt gleich.

- `NEW-audit-zugriffspruefung` **Zugriffsprüfung in die Operationen holen und nur einmal bauen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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
  - Summary: Ob jemand ein Spiel ändern darf, prüft bei zwei Funktionen nur
    die äußere Schicht. Künftig prüft es die Funktion selbst, überall auf
    dieselbe Weise.

- `NEW-audit-verdrahtung` **Bausteine nur noch in der Verdrahtung erzeugen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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

- `NEW-audit-zusammenfassungs-policy` **Zeitpunkt der Zusammenfassung als eigene Policy**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Ob nach einem Zug zusammengefasst wird und welche Züge dazugehören,
    entscheidet eine eigene, austauschbare Policy; `PlayStoryTurn` führt nur
    aus.
  - Completion criteria: 1. Eine typisierte Policy entscheidet über Fälligkeit
    und Fenster und ist ohne Modell getestet, auch an den Grenzen (erster Zug,
    kurze Geschichte, nach dem Neu-Erzählen).
    2. `PlayStoryTurn` rechnet weder Intervall noch Fenster aus und behandelt
    die Policy wie `WorldTrackingPolicy`.
    3. Intervall und Verhalten sind unverändert; ein gescheiterter
    Zusammenfassungs-Aufruf bricht den Zug weiterhin nicht ab.
    4. Katalog und Interface-Docs sind aktualisiert.
  - Summary: Wann die Geschichte zusammengefasst wird, steht fest im
    Zug-Ablauf. Als eigene Regel lässt es sich später leicht ändern.

- `NEW-audit-architekturtests` **Architekturtests auf die Bauregeln ausweiten**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `NEW-audit-verdrahtung`.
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

- `NEW-audit-typpruefung` **Typprüfung für das Backend einrichten**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `NEW-audit-weltfreigabe`.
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

- `NEW-audit-ci` **Automatische Prüfung bei jedem Push einrichten**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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

- `NEW-audit-frontend-regeln` **Architekturregeln für das Frontend festlegen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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
    4. Bestehende Abweichungen sind aufgelistet und haben, wenn sie behoben
    werden sollen, einen eigenen Task.
  - Summary: Die Architekturregeln gelten bisher nur für das Backend. Das
    Frontend bekommt eigene, damit auch dort klein und wiederverwendbar gebaut
    wird.

- `NEW-audit-play-aufteilen` **Play-Ansicht in eigenständige Teile zerlegen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-26.
  - Priority: Normal.
  - Dependencies: `NEW-audit-frontend-regeln`.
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

- `NEW-audit-verlaufsliste` **Verlaufsliste in den Einstellungen nur einmal bauen**
  - Type: Task.
  - Parent: `NEW-audit`.
  - Required for parent: Yes.
  - Status: Open.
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
