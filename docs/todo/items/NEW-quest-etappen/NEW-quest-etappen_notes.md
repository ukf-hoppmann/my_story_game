# NEW-quest-etappen — Quests zählen, was schon geschafft ist

## State

- Goal/Status: Umgesetzt und geprüft auf `claude/quest-etappen`, wartet auf Bestätigung. (2026-12-27)
- Next step: Der Owner spielt ein Testspiel mit dem echten Modell und bestätigt die Aufgabe. (2026-12-27)
- Open: Ob das kleine Modell passende Etappen anlegt und richtig meldet, ist ungeprüft (kein LM Studio in der Cloud). (2026-12-27)
- Decided:
  - Etappen mit Anzahl für alle Quests samt Regeländerungen; 0 von 1 ist der Normalfall (Owner, 2026-12-27)
  - Etappen sind im Wizard und unter „Ziele“ änderbar (Owner, 2026-12-27)
- References: Spec NEW-quest-etappen_spec.md; TASK-134 (Befund und Abwägung), STORY-026, STORY-024

State confirmed after entry 2026-12-27 — Umsetzung (b2c85a51dfd0)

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

