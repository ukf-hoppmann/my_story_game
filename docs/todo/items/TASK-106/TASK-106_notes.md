# TASK-106 — Steckbrief beim Spielstart und für neue Figuren füllen

## State

- Goal/Status: In Umsetzung zusammen mit `TASK-105`. (2026-12-25)
- Next step: Umsetzen, prüfen, nach dem zweiten Testspiel nach `main`. (2026-12-25)
- Open:
  - Nichts.
- Decided:
  - Plan, Regeltexte und angepasste Kriterien freigegeben; ohne Altersvorgabe (Owner, 2026-12-25)
  - Alles freiwillig; leere Felder können im Lauf des Spiels gesetzt werden (Owner, 2026-12-25)
- References: Spec TASK-106_spec.md; TASK-105, STORY-024, TASK-079, TASK-080, TASK-107

State confirmed after entry 2026-12-25 — Freigabe (7d82bc1f49fd)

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
