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

- `TASK-090` **Neue Figuren im Zug als Akteure anlegen; Szene nur als Ort**
  - Uid: 22b60799-c2df-49ec-a796-ea97ad8df8bb.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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

- `TASK-091` **Ungültige Einträge einzeln verwerfen und protokollieren statt den ganzen Zug**
  - Uid: 1db8d1ab-4e67-4e08-adc3-f6460430f84a.
  - Type: Task.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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

- `TASK-082` **Lesbare Anzeige der Inhaltsdatei (Mini-Tool)**
  - Uid: 63cd08c0-5b88-4d4b-9e9b-230d9fad52bd.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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

- `TASK-084` **Denken der Modellaufrufe textfrei messen**
  - Uid: 88188bc1-3cf2-4090-bedd-d41b63c54ebc.
  - Type: Task.
  - Parent: `STORY-019`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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


- `STORY-021` **Log-Viewer übersichtlich machen: gezielt finden statt durchlesen**
  - Uid: 2c10c49a-e8cc-4b97-8ab4-b0359bf52961.
  - Type: Story.
  - Parent: `EPIC-002`.
  - Required for parent: No.
  - Status: Awaiting confirmation.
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
- `TASK-087` **Vergleichs-Tool: Basisrevision im Log, Laden, V0, Benchmarks und Report**
  - Uid: 820d157f-e59b-4588-bff8-6b32220ee1cf.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-088` **Vergleichs-Tool: Varianten V1 (umgedreht) und V2 (zugeschnitten)**
  - Uid: 5e6e0de6-bda8-4447-ad99-ca4ae38dfbdd.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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

- `TASK-089` **Vergleichs-Tool: Variante V3 (zweistufig mit Register)**
  - Uid: 1d0eb189-4228-46ef-8d12-853abe6583c4.
  - Type: Task.
  - Parent: `STORY-020`.
  - Required for parent: Yes.
  - Status: Awaiting confirmation.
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
  - Status: Open.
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

- `TASK-093` **Status „nicht mehr aktiv“ für Fakten und Entitäten**
  - Uid: f206cfa8-f001-4d5f-9249-156fd84b113c.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-094` **Verlust von Gegenständen durch die Extraktion vorschlagen**
  - Uid: 308c6f2b-6239-455d-a074-3b1ee4c82b55.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Open.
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

- `TASK-095` **Szenen-Fakten beim Szenenwechsel ablaufen lassen**
  - Uid: 208eb2d8-adef-4018-b77c-c64da799c45e.
  - Type: Task.
  - Parent: `STORY-022`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-21.
  - Priority: Normal.
  - Dependencies: `TASK-093`.
  - Goal: Die Extraktion ordnet jedem neuen Fakt eine Lebensdauer zu
    (dauerhaft oder Szene). Beim Szenenwechsel werden alle Szenen-Fakten
    nach einer festen Regel ohne Modellaufruf als nicht mehr aktiv markiert.
  - Completion criteria: 1. Fakten tragen eine Lebensdauer.
    2. Die Extraktion schlägt sie vor.
    3. Ein Szenenwechsel markiert Szenen-Fakten als nicht mehr aktiv; die
    Regel ist als eigene Policy umgesetzt und getestet.
    4. Techdocs sind aktualisiert.
  - Summary: Was nur für die aktuelle Szene zählt, verschwindet automatisch,
    sobald die Szene wechselt.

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
