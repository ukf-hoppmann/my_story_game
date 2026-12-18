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

- `TASK-038` **WorldState (Figurenaussehen, Ort) in den Szenenbild-Prompt aufnehmen**
  - Uid: 707f182c-bb51-41f4-8384-77b7b20868f3.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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

- `TASK-039` **Szenenbild automatisch erzeugen (Policy)**
  - Uid: 78fe84cd-1a79-409c-ab50-a74ae96231a7.
  - Type: Task.
  - Parent: `STORY-012`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-10-04.
  - Area: Story-Workflow und API.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Eine SceneImagePolicy entscheidet, wann ohne Knopfdruck ein Bild
    erzeugt wird, z. B. jeden k-ten Zug oder bei Ortswechsel. Der manuelle
    Auslöser bleibt bestehen.
  - Completion criteria: Policy mit konfigurierbarer Regel, deren Auslösung
    nach einem Zug das Bild asynchron startet, ohne den Zug zu blockieren
    oder bei Fehlern scheitern zu lassen; Tests für jede Regel; Doku
    aktualisiert.
  - Summary: Automatische statt nur manueller Bilderzeugung, gesteuert über
    eine Policy.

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
  - Status: Open.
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

- `TASK-064` **Szenenbild-Erzeugung als Composite umbauen (verhaltensgleich)**
  - Uid: 783b2aed-a462-4364-8f33-a2cefbad4b8e.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-065` **Bildkatalog: Typen, TOML-Parser, Persistenz und Import**
  - Uid: 255648a1-1223-4623-9d27-095d3291bdf9.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-066` **Admin-Bildeinstellung: versionierte Auswahl, Prüfregeln und Admin-API**
  - Uid: 6c31eea2-35cb-4a0c-b8ec-c022ea9bce17.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-067` **Bildprompt-Paket: Stil-Aufgaben, Zusatz-Prompt, Einschränkungen und Bildstil je Genre**
  - Uid: 08d2b0a5-1e98-47b0-884d-f5a6893285f5.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-068` **Bild nach Plan erzeugen: Prompt-Stil, Anweisungen, LoRAs und Refine aus der Admin-Einstellung**
  - Uid: 5f0b4d75-04bb-4774-b177-a45617b37692.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-069` **Frontend: Spieler-Knopf ohne Auswahl und Admin-Seite „Bilder“**
  - Uid: 805a2692-833b-4b3b-a465-40cbd815657b.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-070` **Bildsteuerung: Integrationstest, Doku und Betrieb**
  - Uid: 4023e5a3-4209-4d59-bd3a-edc33307a086.
  - Type: Task.
  - Parent: `STORY-018`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-073` **Fortsetzungsvorschläge des letzten Zugs persistieren**
  - Uid: 6c6f460f-1980-4a0d-b786-e6b92eff6c52.
  - Type: Task.
  - Parent: None.
  - Status: Open.
  - Created: 2026-12-18.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Die zuletzt erzeugten Fortsetzungsvorschläge (`continuation_options`)
    bleiben erhalten und werden nach einem Neuladen der Seite wieder
    angezeigt. Bisher sind sie laut `TASK-033` bewusst transient (nur in der
    Antwort des Zugs bzw. der Eröffnung) und gehen beim Neuladen verloren;
    der Spieler sieht dann keine Vorschläge mehr, obwohl der Zug noch offen ist.
  - Completion criteria: 1. Die Vorschläge des jeweils letzten Zugs (auch der
    Eröffnung) werden mit dem Run gespeichert und über die Zustands-API
    geliefert; ältere Vorschläge werden nicht aufbewahrt oder nur der letzte
    Satz gilt.
    2. Nach einem Neuladen zeigt das Frontend die Vorschläge des letzten Zugs
    wieder an; nach einem neuen Zug, einem Zurückspulen („Ab hier neu
    erzählen“) oder einer Spielereingabe sind sie passend ersetzt bzw. entfernt.
    3. Die Persistenz bleibt nicht-kanonisch: Die Vorschläge landen weder in
    `StoryTurn`/`GameState`-Fachlogik noch in Kontext oder Extraktion; die
    Architekturvorgabe zu `continuation_options` (`llm-integration.md` §5/§5a)
    wird dazu vom Projekt-Owner freigegeben und angepasst.
    4. Tests für Speichern, Laden, Ersetzen und Zurückspulen; Doku aktualisiert.
  - Summary: Die Fortsetzungsvorschläge sollen ein Neuladen der Seite
    überleben, statt zu verschwinden.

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

- `TASK-074` **Logzeilen einem Zug und Modellaufruf zuordnen, prod-Lecks schließen**
  - Uid: b423daa4-a492-46bb-82b3-4c7be98ece35.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-075` **Debug-Log in Analyse- und Inhaltsdatei trennen**
  - Uid: 7b2737ac-7a18-4601-9656-5d747018cbd4.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-076` **Prompt, Antwort und Vorschlag strukturell protokollieren**
  - Uid: 5c70267b-c7e9-4bc4-8657-98bcf07132cf.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-077` **Domänen-Ablehnungen mit Code und betroffenem Item melden**
  - Uid: 9c5513c4-3e4b-4f9a-b31a-197d14921a1b.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: Yes.
  - Status: Open.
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
