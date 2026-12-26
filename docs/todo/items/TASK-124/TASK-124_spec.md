# TASK-124 — Spezifikation: Zug ohne Eingabe

Verhalten, Wortlaut der Anweisung und Regeltexte freigegeben durch den Owner am
2026-12-26. Die Regeltexte sind eingetragen.

## Verhalten

- „Weitererzählen“ startet einen normalen Zug ohne Eingabe: Erzählung, Extraktion,
  Zusammenfassung, Vorschläge, automatisches Szenenbild und Dauer sind wie bei
  jedem Zug. Mehrmals hintereinander ist erlaubt, auch direkt nach der Eröffnung.
- Die eigene Figur darf Kleinigkeiten tun, die sich aus der Szene ergeben. Sie
  trifft keine Entscheidung, beginnt nichts Neues und sagt höchstens ein kurzes
  Wort. Das gilt bei jeder Einstellung der Spielerfreiheit, auch bei `strict`.
- Im Verlauf steht kein „Du: …“ und keine Sprechblase des Spielers. Der Abschnitt
  steht in der Box des Textes, den er fortsetzt, getrennt durch eine dünne
  Linie. Das gilt in Chat und Fließtext, für mehrere Fortsetzungen
  hintereinander und auch nach der Eröffnung.
- Bild und Neu-Erzählen stehen einmal unter der Box und gelten für den neuesten
  Abschnitt. Am Ende jeder Linie steht ein kleines, blasses „Abschnitt darüber
  neu erzählen“; unter der Eröffnung fehlt es, weil sie kein Zug ist. Bilder
  früherer Abschnitte bleiben an ihrer Stelle.
- „wird erzählt…“ und ein Fehler erscheinen in derselben Box unter der Linie;
  nach einem Fehler wiederholt der Knopf unter der Box den gescheiterten Zug.

## Anweisung an das Modell

Neuer Prompt-Eintrag `story_continuation` (Task) in `1.toml` und allen fünf Sets,
wortgleich:

> Der Spieler gibt diesmal nichts vor. Erzähle direkt vom letzten Satz aus
> weiter. Ist eine Frage offen, wird sie zuerst beantwortet. Die anderen Figuren
> handeln und sprechen von sich aus, und die Szene kommt erkennbar voran.
> Wiederhole nicht, was schon erzählt ist.
>
> Gibt es eine Spielerfigur, darf sie dabei Kleinigkeiten tun, die sich aus der
> Szene ergeben, zum Beispiel nicken, zuhören oder mitgehen, auch wenn der
> Agency-Modus sonst keine Handlung ohne Eingabe erlaubt. Sie trifft keine
> Entscheidung, beginnt nichts Neues und sagt höchstens ein kurzes Wort. Müsste
> sie sich entscheiden, endet der Abschnitt davor.

- Task-Text, Direktiven und Konfiguration von `story_generation` gelten weiter.
  Der neue Text ersetzt nur den Teil `[user_prompt]` der Anfrage und steht dort
  als eigener Teil `[continue]` am Ende.
- Den fehlenden Eintrag trägt `SeedPromptPackages` beim Start in eine vorhandene
  Datenbank nach. Ein Leeren ist nicht nötig.

## Daten und Schnittstellen

- „Keine Eingabe“ ist `None` bzw. `NULL`, nie ein leerer oder fester Text:
  `StoryTurn.player_input`, `NewPlayerInput.text`, `PlayerInput.text`,
  `SummarizedTurn.player_input` und die Anfragen auf dem Weg dahin. Ein leerer
  Text bleibt ungültig.
- Migration 022: `NOT NULL` entfällt bei `player_inputs.text` und
  `story_turns.player_input`; die Prüfung auf nichtleeren Text bleibt.
- `StoryGenerationRequest` trägt genau eines von beiden: Eingabe oder Anweisung
  zum Weitererzählen.
- `POST …/turns`: `player_input` bleibt Pflichtfeld, `null` heißt weitererzählen;
  fehlend oder leer bleibt 422. Antworten liefern `player_input` und `text` als
  `string | null`.
- `POST …/replay`: unverändert. `null` erzählt den Zug unverändert neu, ein Text
  ersetzt ihn. Einen Zug mit Text in einen ohne Text umzuwandeln, gehört nicht
  dazu.
- Zeile „Spieler: …“ in früheren Zügen, Zusammenfassung und Bildprompt: ein
  gemeinsamer Baustein statt heute drei gleicher Stellen; ohne Eingabe entfällt
  die Zeile.
- Kontextauswahl: Ohne Eingabe zählt nur die letzte Erzählung.
- Oberfläche: ein Knopf neben dem Eingabefeld in `Play.tsx`, dessen Text sagt,
  was ein Klick tut: „Weitererzählen“ bei leerem Feld (nur mit Rahmen),
  „Handlung ausführen“ mit Text und „Neu erzählen“ beim Neu-Erzählen (rot). Er
  ist in jedem Zustand gleich breit; passt er nicht neben das Feld, füllt er die
  Zeile darunter. Enter sendet nur einen Text ab, nie das leere Feld. Beim
  Neu-Erzählen eines Zugs ohne Eingabe darf das Feld leer bleiben.
- Werkzeuge: Die Export-Übersicht zeigt die letzte Eingabe und muss `null`
  vertragen.

## Regeltexte (eingetragen)

`story-turn` Regel 7, am Ende:

> An input MAY have no text: the player lets the story continue. It is stored,
> run, re-run and committed like any other input. Its story request carries the
> continuation instruction of the prompt package instead of a player input; the
> player's character may do small things that follow from the scene, but makes
> no decision.

`llm-integration` §5, erster Punkt, statt „and the current user prompt“:

> and the current user prompt or, when the player gave none, the continuation
> instruction.

## Prüfung

- Tests: Zug ohne Eingabe von der API bis zur Datenbank, zweimal hintereinander,
  im Zusammenfassungsfenster, neu erzählt (unverändert und mit Text), gescheitert
  und wiederholt; leerer Text bleibt abgelehnt; Wortlaut in allen Sets gleich.
- Migration auf einer Datenbank mit vorhandenen Zügen.
- Oberfläche: Zustände des Knopfs, Verlauf ohne Sprechblase, gemeinsame Box in
  beiden Ansichten (Linie, Knöpfe, laufender und gescheiterter Zug), schmale
  Breite.
- Ob das Modell die Szene voranbringt und die Figur zurückhaltend bleibt, zeigt
  nur ein Spiel mit echtem Modell.
