# NEW-hauptquest-neu-starten — Nach dem Ende einer Hauptquest eine neue starten

## State

- Goal/Status: Spec und Regeln stehen, die Umsetzung läuft in einer eigenen Session mit Sonnet. (2026-12-27)
- Next step: Ergebnis prüfen und im Browser mit echtem Backend durchspielen. (2026-12-27)
- Open: Merge nach `main` erst nach Rückfrage beim Owner. (2026-12-27)
- Decided:
  - Nach dem Ende fragen statt automatisch die nächste Quest ableiten (Owner, 2026-12-27)
  - Umsetzung in einer neuen Session mit Sonnet (Owner, 2026-12-27)
- References: Spec NEW-hauptquest-neu-starten_spec.md; STORY-026, TASK-132, TASK-133, NEW-quest-etappen

State confirmed after entry 2026-12-27 — Mit den Etappen zusammengeführt (375620aa4ae1)

## 2026-12-27 — Freigabe und Spec

### Discussed

- Die Möglichkeiten mit Vor- und Nachteilen stehen in den Notizen von `STORY-026`.
- Der Vorschlag nannte `story-turn` Regeln 4 und 9. Beim Schreiben der Spec zeigte sich, dass `llm-integration` §6d dieselbe Entscheidung noch einmal enthält (ein zweiter Aufruf im Zug leitet die nächste Quest ab). §6d und die Testliste in §8 sind deshalb mit angepasst.
- Der Vorschlag versprach auf der Karte auch den Satz aus der Erzählung. Der Beleg wird aber nur im Zug benutzt und nicht gespeichert; Belege des Modells dürfen nicht in den Spielstand (`llm-integration` §6). Der Satz steht im Abschnitt direkt über der Karte, sie kommt deshalb ohne ihn aus.
- Abgelehnte Titel gehen mit der Anfrage mit, damit „Anderer Vorschlag“ nicht dasselbe bringt. Sie stehen bei den beendeten Quests, so bleibt der Prompt-Text gleich, auch in Datenbanken, in denen der Admin ihn geändert hat.
- „Abbrechen“ kam in der Spec dazu, damit ein offener Vorschlag wieder verschwindet.

### Decided

- Task unter `STORY-026`, Regeländerung und Umsetzung in einer neuen Session mit Sonnet (Owner).

### Open

- Merge nach `main`: Die Erlaubnis vom 2026-12-27 galt für `TASK-131` bis `TASK-133`.

## 2026-12-27 — Mit den Etappen zusammengeführt

### Discussed

- Während die Session lief, kam `NEW-quest-etappen` nach `main` und änderte dieselben Dateien und Regeln. `main` ist in den Arbeitsbranch geführt, die Spec um die Etappen ergänzt: Der Vorschlag bringt sie mit, sie sind vor dem Starten änderbar wie im Wizard.
- Am freigegebenen Verhalten ändert sich nichts: Das Spiel zählt und beendet, eine neue Quest startet der Spieler.

### Open

- Siehe Kopf.
