# TASK-106 — Steckbrief beim Spielstart und für neue Figuren füllen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend und Frontend 0.7.0). (2026-12-26)
- Next step: Im zweiten Testspiel ansehen, wie gut das Modell den Steckbrief füllt (`TASK-104`). (2026-12-26)
- Open:
  - Wie zuverlässig das Modell den Steckbrief füllt, ist mit echtem Modell nicht gemessen (2026-12-25)
- Decided:
  - Steckbrief vor dem zweiten Testspiel nach `main` (Owner, 2026-12-26)
  - Plan, Regeltexte und angepasste Kriterien freigegeben; ohne Altersvorgabe (Owner, 2026-12-25)
  - Alles freiwillig; leere Felder können im Lauf des Spiels gesetzt werden (Owner, 2026-12-25)
- References: Spec TASK-106_spec.md; TASK-105, STORY-024, TASK-079, TASK-080, TASK-107

State confirmed after entry 2026-12-26 — Abgeschlossen (4c0c08a7405b)

## 2026-12-25 — Wer füllt den Steckbrief?

### Discussed

- Der Owner will alle Felder freiwillig haben; sie sind vorbereitet und können auch im Lauf des Spiels gesetzt werden.
- Kernfrage: Was tut das Modell, wenn der Text etwas nicht nennt?

| Weg | Für | Gegen |
|---|---|---|
| Nur eintragen, was der Text nennt; Leeres später füllen (gewählt für den Plan) | passt zu „alles freiwillig“; kein zusätzlicher Modellaufruf; nichts Erfundenes | am Anfang können viele Felder leer sein |
| Fehlendes vom Modell erfinden lassen | Steckbrief sofort voll | eigener Aufruf beim Start und bei neuen Figuren |

- Entwurf dazu: Ein ausgefülltes Feld ändert kein Zug. Ohne diese Grenze käme das ständige Überschreiben zurück, das `TASK-101` abgestellt hat.
- Kleine Modelle schreiben gern „unbekannt“ in leere Felder. Das würde ein Feld dauerhaft sperren und gilt deshalb als leer.
- Vorgeschlagene Anpassung im Backlog, erst nach Freigabe: Goal und Kriterium 3 sagen heute, eine neue Figur bekomme den Steckbrief einmalig beim Anlegen. Neu: beim Anlegen, was genannt ist; Leeres füllt später ein Zug oder der Nutzer. Ebenso Kriterium 2 von `TASK-105`: kein Zug ändert eine ausgefüllte Angabe.

### Decided

- Alles freiwillig; Leeres kann im Lauf des Spiels gesetzt werden (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Der Owner gibt den Plan zur Umsetzung frei. Die angebotene Erweiterung um die Altersvorgabe wählt er nicht; sie bleibt in `TASK-080`.

### Decided

- Umsetzung auf dem Arbeitsbranch, mit Regeltexten und angepassten Kriterien (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec, auf dem Arbeitsbranch (c79c8c5, 42fcfdb). Alle Kriterien sind erfüllt und getestet, auch der Ablauf Spielstart, Zug, Ändern, Neu-Erzählen in einem Test. Geprüft ohne echtes Modell.
- Festlegungen dabei:
  - Änderungen im Vorschlag zählen nicht als Bearbeitung im laufenden Spiel. Der Spielstart bleibt beim Zurückspulen ohnehin erhalten, und was ein Zug später füllt, soll mit ihm zurückgenommen werden.
  - Als leer gelten auch Wendungen wie „Alter nicht genannt“ oder „n/a“, nicht aber Angaben mit Inhalt wie „Vater unbekannt“.
  - Neue Log-Gründe: `character_description`, `unusable_profile_text`, `profile_already_filled`.
- Geänderte Prompts wirken nur mit leerer Datenbank oder nach dem Zurücksetzen der Prompts.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — In `main`

### Discussed

- Gemergt und als 0.7.0 veröffentlicht; Begründung und Folgen stehen in `STORY-024`.

### Decided

- Vor dem zweiten Testspiel nach `main` (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
