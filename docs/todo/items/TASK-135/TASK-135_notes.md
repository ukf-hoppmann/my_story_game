# TASK-135 — Quests zählen, was schon geschafft ist

## State

- Goal/Status: Abgeschlossen und bestätigt, in `main` (Backend 0.12.0, Frontend 0.10.0). (2026-12-30)
- Next step: Keiner; das Testspiel mit echtem Modell ist `TASK-134`. (2026-12-30)
- Open:
  - Ob das kleine Modell passende Etappen anlegt und richtig meldet, ist ungeprüft (kein LM Studio in der Cloud). (2026-12-27)
- Decided:
  - Wackeligen Frontend-Test berichtigen (Owner, 2026-12-27)
  - Zusammen mit den Gegenständen nach `main` (Owner, 2026-12-27)
  - Etappen mit Anzahl für alle Quests samt Regeländerungen; 0 von 1 ist der Normalfall (Owner, 2026-12-27)
  - Etappen sind im Wizard und unter „Ziele“ änderbar (Owner, 2026-12-27)
- References: Spec TASK-135_spec.md; TASK-134 (Befund und Abwägung), STORY-026, STORY-024

State confirmed after entry 2026-12-30 — Bestätigt (bb13cc4ca3d3)

## 2026-12-27 — Freigabe und Einzelheiten

### Discussed

- Befund, Wege A bis C und die Frage nach einfachen Quests stehen in `TASK-134`.
- Reihenfolge: nach den Gegenständen, weil beide Freigabe und Prompts ändern.
- Beim Ausarbeiten festgelegt:
  - Eine Änderung der Etappen, die die Quest erfüllen würde, wird abgelehnt. Sonst könnte der Spieler sie über die Anzahl doch selbst als erledigt markieren; das hat der Owner für `STORY-026` vorerst ausgeschlossen.
  - „Wieder öffnen“ nimmt den zuletzt gezählten Eintrag zurück. Sonst wäre die Quest offen und zugleich voll.
  - Gespeichert werden Name und Zug, nicht die Belegstelle: `llm-integration` §6 verbietet, Belege des Modells zu übernehmen.
- Regeltext: Genannt waren `llm-integration` §6d und `story-turn` Regel 4. Als Folge ändern sich auch `llm-integration` §5a, §6b und §8 sowie `story-turn` Regel 9, weil sie aufzählen, was eine Quest enthält und was der Spieler daran ändern darf.

### Decided

- Etappen umsetzen, als neue Aufgabe unter `STORY-026`, in einer neuen Session mit Sonnet (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec; Regeltext und Prompts wörtlich übernommen. Migration 028.
- Kleine Auslegungen beim Umsetzen:
  - Ein Ziel ohne angegebene Etappen hat in der Domäne eine aus dem Titel; ein erledigtes dazu den Eintrag am Zug seines Endes (wie die Migration).
  - Ein gezählter Eintrag ohne Namen fällt mit `goal_stages_invalid` weg.
  - Meldet das Modell trotz Schema `completed`, gilt das als `open`; das Gezählte bleibt.
  - Zählen und Beenden steckt in `judge_check`; Zug, Folgequest und „Noch mal prüfen“ benutzen dieselbe Funktion.
  - Die Etappen im Erzähl-Prompt stehen als „— Etappen: …“ hinter der Zielzeile.
- Geprüft: Backend-Tests mit echtem PostgreSQL (3332 bestanden, 10 nur mit LM Studio), Architekturtests, mypy, Tools-Tests, Frontend-Tests (592), Typprüfung, Lint, Build. Durchlauf der Spec als Test `test_quest_stages_walkthrough.py`. Wizard, „Ziele“ und Seitenfeld im Browser bei 1366 und 390 px mit Test-Doubles statt Modell; die App kennt nur das dunkle Design.
- Nicht geprüft: LM Studio und jedes echte Modell; Anmeldung über Keycloak (im Browser ersetzt).
- Beobachtet: Der Frontend-Test „hides the button while an input is running“ fiel einmal im Gesamtlauf und lief danach fünfmal grün.
- Hinweis für den Betrieb: Prompts, die in den Einstellungen von Hand geändert wurden, behalten ihren alten Text; die neuen Texte kommen dann erst nach „Zurücksetzen“ an.
- Aus der Gegenprüfung behoben: Ein Kürzel wie „s²“ oder eine sehr lange Ziffernfolge ließ den Zug mit `internal_error` scheitern. Jetzt fällt nur der Eintrag als `goal_stage_unknown` weg.

## 2026-12-27 — In `main`, wackeliger Frontend-Test

### Discussed

- Merge 81fe6ab, Backend 0.12.0 und Frontend 0.10.0. Alle Prüfungen auf diesem Stand grün; der Frontend-Lauf war einmal rot, die Wiederholung bestand mit 592.
- Ursache des roten Tests „hides the button while an input is running“ (`Play.test.tsx`): Die Testdaten melden als offene Eingabe `in-5`, die Abfrage antwortet aber mit `in-1`, der Eingabe eines fertigen Zugs. Kommt diese Antwort vor der Prüfung an, gilt nichts mehr als laufend, und der Knopf ist wieder da. Der Server antwortet immer mit der angefragten Nummer, das Spiel ist nicht betroffen.
- Der Test fällt auch auf dem vorherigen `main` (e162fe2) sporadisch durch, ist also nicht durch die Etappen entstanden.
- Vorschlag: Die Abfrage in diesem Test mit `in-5` antworten lassen, eine Zeile. In einer Wegwerf-Kopie war er damit 6-mal von 6 grün.

### Decided

- Übernahme nach `main` (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Frontend-Test berichtigt

### Discussed

- „hides the button while an input is running“ (`Play.test.tsx`) antwortet jetzt mit derselben Eingabe-Nummer, die das Spiel als offen meldet. Sechs gleichzeitige Läufe und der ganze Frontend-Lauf (592) sind grün.

### Decided

- Berichtigung freigegeben und nach `main` (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-30 — Bestätigt

### Discussed

- Abschlusskriterien einzeln gegen Code, Spec und Tests geprüft; alle erfüllt.
- Auf `main` (e09b4bb) erneut gelaufen: Backend 3407 bestanden, 10 übersprungen (LM Studio); Tools 220; Frontend 666; mypy, Typen und Lint ohne Befund.

### Decided

- Aufgabe abgeschlossen (Auftrag des Owners: prüfen und bei Abschluss bestätigen).

### Open

- Verhalten mit echtem Modell: `TASK-134`.
