# TASK-080 — Story-Prompt überarbeiten

## State

- Goal/Status: Sammelbecken für Mängel am Story-Prompt; Kennzeichnung der Spielerfigur ist erledigt (`TASK-125`), der Rest offen. (2026-12-26)
- Next step: Altersvorgabe als erstes Stück planen und dem Owner den Wortlaut vorlegen. (2026-12-26)
- Open:
  - Genannte Lösungen sollen auch wirken oder ihr Scheitern erklärt werden; Vorschlag im Eintrag „Lösungsweg in der Geschichte verschiebt sich“ (2026-12-31)
  - Ob „Dialoglastig“ mit dem neuen Text spürbar mehr Gespräch bringt; mit einem Modell nicht geprüft (2026-12-26)
  - Szenenbilder: Sperre vor dem Rendern und Altersprüfung am fertigen Bild, siehe Eintrag „Alterstest für Szenenbilder“ (2026-12-26)
  - Wortlaut der Altersvorgabe; Vorschlag vom 2026-12-24: keine Romantik oder Erotik mit Figuren unter 18 oder ohne geklärtes Alter (2026-12-26)
  - Welche Sichtbarkeitsstufen als verborgen gelten (mindestens `director_only`, eventuell Wissen anderer Figuren), wie sie im Prompt erscheinen und was im Director Mode ohne Spielerfigur gilt; wirkt erst nach `TASK-049` (2026-12-26)
  - Gedächtnis: Abstand der Zusammenfassung auf 3 stellen oder die Vorgaben in `app.toml` ändern (2026-12-26)
  - Wie die Welt-Prämisse (Punkt 4) gespeichert wird; berührt `GameConfiguration`, Persistenz und Architektur (2026-12-18)
  - Was das Konfus-Werden verursacht (Hypothesen A–E im Eintrag vom 2026-12-18) und welche Gegenmaßnahme zuerst kommt (2026-12-18)
- Decided:
  - `prose_style` bestimmt die Menge an Dialog und geht den allgemeinen Stilregeln vor; `dialogue_driven` verlangt etwa ein Viertel bis drei Viertel wörtliche Rede, wenn es etwas zu besprechen gibt (Owner, 2026-12-26)
  - Die Altersvorgabe gehört zu diesem Task (Kriterium 4) und kommt zuerst (Owner, 2026-12-26)
  - `TASK-018` geht in Kriterium 3 auf (Owner, 2026-12-26)
  - Dieses Item sammelt weitere Auffälligkeiten am Story-Prompt (2026-12-18)
- References: TASK-018, TASK-049, TASK-079; Code `application/generate_story.py`, `application/story_prompt_sections.py`, `application/select_always_included.py`, `application/apply_selection_budget.py`, `infrastructure/llm/openai_compatible/story_generation_wire.py`, `Backend/prompts/story.base/1.toml`, TASK-117, TASK-125, TASK-104

State confirmed after entry 2026-12-31 — Lösungsweg in der Geschichte verschiebt sich (8823f97f5d04)


## 2026-12-18 — Analyse: Welches Wissen geht in den Story-Prompt

### Discussed

Aufbau des Prompts für den nächsten Story-Text:

- System-Nachricht: Task-Text `story_generation` und Direktiven (`npc_agency`, `narrative_boundaries`, `genre_plot_variation`) aus `story.base/1.toml`.
- User-Nachricht mit vier Blöcken: `[configuration]` (Sprache, Optionen, Grenzen), `[world_state]` (scene, entities, relations, facts, knowledge, rules, goals), `[story_state]` (letzte 3 Zusammenfassungs-Segmente, letzte 2 Züge), `[user_prompt]` (aktuelle Eingabe).
- Der Weltausschnitt ist begrenzt (max. 15 Entitäten, 20 Fakten, 10 Ziele). Quellen: gesteuerte Figur, Szenen-Orte samt Figuren, Namen in Eingabe und letzter Erzählung, direkte Nachbarn. Regeln und offene Haupt-Ziele kommen immer mit.

Auslöser: Die AI hat beim Denken vermutet, wer der Spieler ist, obwohl es Weltwissen ist.

Befunde (Lücken):

1. Spielerfigur nicht benannt: `controlled_entities` wird befüllt, aber nie gerendert. Die Figur steht nur als normale Zeile in `[entities]`, und „Rolle: player“ nur, wenn sie ein `actor`-Objekt hat. Nirgends steht, dass `[user_prompt]` die Handlung dieser Figur ist.
2. Sichtbarkeit fehlt: `Visibility` wird bewusst nicht gerendert, verborgene und bekannte Fakten sind im Prompt nicht zu unterscheiden (Überschneidung mit `TASK-018`).
3. `[knowledge]` ist inhaltsleer: „X weiß seit Zug N von einer der genannten Tatsachen“, ohne die Tatsache.
4. Keine Welt-Prämisse: `GameConfiguration` hat nur Sprache, Profil-Optionen, Grenzen und Paket-Referenz; kein Setting-/Ausgangslage-Text.
5. Kurzes Gedächtnis (2 Züge, 3 Segmente) und grobes Kürzen: Fakten und Ziele über dem Limit werden in Listenreihenfolge gekappt, ohne Rangfolge.

Vorschlag (noch nicht umgesetzt): (1) Block `[player_character]` mit Name, Beschreibung, Zustand, Wissen und Zeile im Task-Text, dass `[user_prompt]` die Handlung dieser Figur ist; (2) Fakten nach Sichtbarkeit trennen; (3) Wissenseinträge mit Fakt-Text rendern; (4) Welt-Prämisse einführen; (5) Budget und Rangfolge prüfen.

### Decided

- Es wird dieses Sammel-Item angelegt; weitere Auffälligkeiten am Story-Prompt kommen hier hinein.

### Open

- Welche Punkte zuerst umgesetzt werden.
- Wie die Welt-Prämisse gespeichert wird.
- Abgrenzung zu `TASK-018` und `TASK-049`.

## 2026-12-18 — Story wird mit der Zeit konfus

### Discussed

Beobachtung des Owners: Die Story fängt gut an, wird aber mit der Zeit immer konfuser, und das Modell schreibt Sätze, die wenig Sinn ergeben. Beispiel: „Miriam dreht sich um, sammelt ihr Haar mit dem Nacken im Handgelenk und hält die Arme einen Moment zu hoch — wartend, ob er eingreift. Hinter der Flurtür war es still.“ („mit dem Nacken im Handgelenk“ ist körperlich unsinnig.) Vermutung des Owners: Der Prompt wird mit der Zeit zu voll.

Hypothesen aus dem Code (noch nicht an einem echten Lauf gemessen):

- A. Eigene Fehler werden zum Vorbild: `[story_state]` enthält die letzten 2 Züge im Wortlaut. Ein schiefes Bild steht dann im nächsten Prompt und wird nachgeahmt oder überboten; dazu kommen die Zusammenfassungen, die solche Sätze festschreiben können.
- B. Der Weltausschnitt wächst und wird unruhig: Die Extraktion legt Zug für Zug Entitäten, Fakten und Beziehungen an. Das Limit (15 Entitäten, 20 Fakten, 10 Ziele) kappt in Listenreihenfolge, nicht nach Relevanz; ältere oder unwichtige Fakten verdrängen dann aktuelle, und Fakten werden nicht veraltet entfernt (siehe `TASK-079`: altes Anfangswissen bleibt liegen).
- C. Zusammenfassungen verlieren Genauigkeit: Pro Zug gehen nur 3 Segmente und 2 Züge ein; Details der Zeit dazwischen (wer steht wo, was trägt wer, wer weiß was) sind nur über Fakten rekonstruierbar. Nach vielen Zügen widersprechen sich Zusammenfassung, Fakten und letzte Züge.
- D. Körper- und Raumzustand fehlt: Haltung, Position im Raum und Gegenstände in der Hand stehen nicht im Weltzustand. Das Modell muss sie aus Prosa erraten und baut dabei unmögliche Gesten.
- E. Der Prompt ist im Verhältnis zur Aufgabe sehr lang und nach Blöcken statt nach Wichtigkeit geordnet; Anweisungen im System-Prompt (Absätze, wörtliche Rede, 3–4 Vorschläge, Agency, Genre-Variation) konkurrieren mit viel Kontext. Modellseitig laufen Erzählungen mit `temperature = 0.5` (`Backend/configs/llm.toml`); das gewählte Modell und seine Größe sind für die Qualität entscheidend, aber hier nicht erfasst.

Ideen, was man tun kann (alle ungeprüft, nach Aufwand sortiert):

1. Messen statt raten: Pro Zug Prompt-Größe (Zeichen/Tokens je Block) und Anzahl Entitäten, Fakten, Ziele protokollieren (Anschluss an die Logzeilen aus `STORY-019`/`TASK-078`) und an einem langen Lauf sehen, ab welchem Zug die Qualität kippt.
2. Qualitätsanweisung im Task-Text: Körperlich und räumlich nachvollziehbare Bilder verlangen, keine Verrenkungen, bildhafte Vergleiche sparsam; „was die Figur gerade körperlich tut“ vor dem Schreiben kurz prüfen lassen.
3. Letzte Züge verschlanken: Statt 2 Züge Volltext nur den letzten Zug im Wortlaut und davor eine knappe Zusammenfassung; oder die Länge der mitgegebenen Prosa deckeln. Das verringert die Nachahmung von Fehlern (A).
4. Rangfolge beim Kürzen: Fakten und Ziele nach Relevanz ordnen (Bezug zur Szene, Alter, Wichtigkeit) statt in Listenreihenfolge zu kappen (B); veraltete Fakten abbauen (Anschluss an `TASK-079`).
5. Prompt umsortieren und straffen: Zuerst Aufgabe, Spielerfigur und Szene, dann aktuelle Eingabe; Hintergrund und Geschichte danach. Die Spielerfigur ausdrücklich benennen (Punkt 1 oben), damit weniger geraten wird.
6. Körper- und Raumzustand aufnehmen: Aktueller Aufenthaltsort ist da; Haltung, Position zueinander und gehaltene Gegenstände fehlen. Als Fakt oder Zustand je Figur in der Extraktion mitführen (D).
7. Zusammenfassung verbessern: Zusammenfassungen sollen Zustand festhalten (wer, wo, mit wem, was offen), nicht Stimmung; regelmäßig aus Fakten gegenprüfen (C).
8. Zweiter Durchgang: Ein kurzer Prüf- oder Überarbeitungsschritt, der unsinnige Sätze erkennt; teuer (zweiter Modellaufruf), daher erst, wenn 1–7 nicht reichen.
9. Anderes oder größeres Modell für den Story-Text und niedrigere Temperatur ausprobieren; beides ist Konfiguration (`llm.toml`) und braucht keine Codeänderung.

### Decided

- Der Befund wird in diesem Sammel-Task geführt; es ist noch nichts entschieden, welche Maßnahme zuerst kommt.

### Open

- Welche Hypothese trifft zu: erst messen (Idee 1) oder direkt Idee 2/3 probieren?
- Welches Modell und welche Prompt-Größe lagen bei der beobachteten Story vor?
- Ob Idee 6 (Körper- und Raumzustand) ein eigener Task wird, weil sie die Extraktion und den WorldState berührt.

## 2026-12-24 — Altersvorgabe gilt nur im Genre `romance`

### Discussed

- Befund aus der Auswertung in `TASK-083`: Dass an romantischen oder erotischen Momenten nur Erwachsene beteiligt sind, steht nur im Text des Genres `romance`. Mit einem anderen Genre und Inhaltsprofil `mature` erreicht die Vorgabe das Modell nicht. Im ausgewerteten Lauf fehlte sie, und kein Alter war festgelegt.
- Vorschlag: eine immer aktive Direktive für Eröffnung und Zug, unabhängig von Genre und Inhaltsprofil: keine Romantik oder Erotik mit Figuren unter 18 oder ohne geklärtes Alter. Für das Szenenbild entsprechend.
- Reine Prompt-Änderung in `story.base/1.toml` und den Sätzen unter `sets/`; das Alter als festes Feld einer Figur steht in `TASK-079`.

### Decided

- Noch nichts.

### Open

- Ob die Direktive vorgezogen wird; Empfehlung: ja, weil klein und unabhängig.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Stand der Befunde vom 2026-12-18: Punkt 1 ist zum Teil erledigt, die Spielerfigur trägt im Weltausschnitt „Spielerfigur“ (`TASK-125`). Die Größe der Prompt-Teile wird geloggt (Idee 1 beim Konfus-Werden). Offen bleiben Punkt 2 bis 5.
- Aus `TASK-018` übernommen: Die Kontextauswahl filtert bewusst nicht nach `Visibility`, damit das Modell auf verdeckte Ziele hinarbeiten kann. Zu beobachten ist, ob es verdeckte Plotpunkte dadurch vorzeitig ausspricht.
- Gedächtnis: Laut Messung in `TASK-117` decken die Zusammenfassungen bei Abstand 1 nur die zwei Züge ab, die ohnehin im Wortlaut im Prompt stehen; Älteres fehlt. Bei zwei Zügen im Wortlaut ist 3 der größte Abstand ohne Lücke (bei 4 kann ein Zug fehlen). Der Abstand ist unter Einstellungen, „Spiel“ änderbar.
- Altersvorgabe: Im Satz `sets/gemini_combined.toml` steht sie für den Erzähltext auch beim Genre `romance` nicht, nur im Bildstil.
- Open from 2026-12-24 (ob die Direktive vorgezogen wird) resolved: ja.

### Decided

- Altersvorgabe als Kriterium 4 aufnehmen und zuerst angehen; `TASK-018` hier zusammenführen (Owner).

### Open

- Siehe Kopf.

## 2026-12-26 — „Dialoglastig“ bringt kaum mehr Dialog

### Discussed

- Beobachtung des Owners: Mit „Dialoglastig & Persönlich“ kommt nicht spürbar mehr Dialog als mit den anderen Stilen. Geprüft sind nur die Texte, nicht echte Ausgaben.
- Die Auswahl kommt beim Modell an. Der Stil hing aber an einem einzigen Satz (91 Zeichen, ohne Menge) gegen gut 6.000 Zeichen allgemeine Regeln in `gemini_combined`; kein Satz gab dem Prosa-Stil Vorrang.
- „Dialoglastig“ hat die Länge `standard` („ein bis zwei Absätze“). In `gemini_combined`, `chatgpt` und `chatgpt_gemini` verlangte dagegen die Länge `long`, die zu „Episch“ gehört, ausdrücklich mehr Raum für Dialoge.
- Wörtliche Rede ist in allen Stilen Pflicht, deshalb ist der Abstand klein.
- Vorschlag: neuer Text für `dialogue_driven`, ein Satz zum Vorrang des Prosa-Stils in Eröffnung und Zug, „Dialoge“ aus `long` streichen; alles in allen sechs Prompt-Dateien.
- Verworfen: fest mindestens zwei Drittel wörtliche Rede. Der Owner will eine Spanne; ohne sinnvolles Thema soll die Szene auch nur beschrieben werden dürfen, mit Thema soll aber wirklich etwas kommen.
- Unverändert: Bei Agency `strict` sagt die Spielerfigur nichts von sich aus; mehr Gespräch kommt von den anderen Figuren.

### Decided

- Spanne von etwa einem Viertel bis drei Viertel, die beiden anderen Änderungen wie vorgeschlagen (Owner).

### Open

- Wirkung mit einem echten Modell; vorhandene Datenbanken behalten die alten Texte bis zum Zurücksetzen.

## 2026-12-26 — Alterstest für Szenenbilder

### Discussed

- Frage des Owners: Gibt es einen Test, welches Alter die dargestellten Personen haben? Nein, weder vor dem Rendern noch am fertigen Bild.
- Stand im Code: Das Alter aus dem Steckbrief geht als Freitext in den Bildprompt, wenn es ausgefüllt ist. Automatische Tests prüfen nur diese Weitergabe. „Ausschließlich erwachsene Figuren“ steht nur im Bildstil des Genres `romance`; die Direktive `image_restrictions` wird leer ausgeliefert.
- Vorschlag in drei Stufen:
  1. Feste Vorgabe für alle Genres in Eröffnung, Zug und Szenenbild (Kriterium 4). Klein, aber das Modell kann sie missachten.
  2. Sperre vor dem Rendern: Der Schritt, der den Bildprompt schreibt, meldet zusätzlich, ob die Szene intim ist und ob alle Sichtbaren eindeutig erwachsen sind. Intim und jemand unter 18 oder mit unklarem Alter: kein Bild, Meldung am Bild, kein Aufruf bei Modal. Verlässt sich auf das Urteil des Modells.
  3. Altersschätzung am fertigen Bild mit einem Bildmodell. Erfasst als einzige das wirkliche Ergebnis, ist aber nahe 18 und bei gemalten Stilen ungenau; braucht einen Sicherheitsabstand, kostet je Bild einen weiteren Aufruf.
- Empfehlung: Stufe 1 und 2 zusammen, danach Stufe 3 mit echten Bildern ausprobieren.

### Decided

- Noch nichts.

### Open

- Ob Stufe 1 und 2 umgesetzt werden und ob Stufe 3 folgt.

## 2026-12-31 — Lösungsweg in der Geschichte verschiebt sich

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`.

- Der Bordcomputer nannte nacheinander drei verschiedene Bedingungen für dieselbe Reparatur (Zug 2, 4 und 8). Der Spieler erfüllte die zweite in Zug 6, danach wurde es schlechter statt besser, und eine neue kam dazu. Die Geschichte erklärte das nicht.
- Ein Messwert aus der Eröffnung war einen Zug später ohne Anlass ein anderer.
- Mögliche Ursache: Der Prompt sagt nirgends, dass eine genannte Lösung auch gelten muss. Nicht geprüft; es ist ein Spiel mit einem kleinen Modell.
- Vorschlag: ein Satz im Story-Prompt. Was die Geschichte als Weg zur Lösung nennt, wirkt auch, wenn der Spieler es tut; wirkt es nicht, sagt die Erzählung, warum.

### Decided

- Noch nichts.

### Open

- Satz aufnehmen?
