# TASK-136 — Nach dem Ende einer Hauptquest eine neue starten

## State

- Goal/Status: Abgeschlossen und bestätigt, in `main` (Backend 0.13.0, Frontend 0.11.0). (2026-12-30)
- Next step: Keiner; das Testspiel mit echtem Modell ist `TASK-134`. (2026-12-30)
- Open: Mit einem echten Modell nicht getestet; das zeigt das Testspiel `TASK-134`. (2026-12-27)
- Decided:
  - Merge nach `main` (Owner, 2026-12-28)
  - Nach dem Ende fragen statt automatisch die nächste Quest ableiten (Owner, 2026-12-27)
  - Umsetzung in einer neuen Session mit Sonnet (Owner, 2026-12-27)
- References: Spec TASK-136_spec.md; STORY-026, TASK-132, TASK-133, TASK-135

State confirmed after entry 2026-12-30 — Bestätigt (f29ed4a38e0c)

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

- Während die Session lief, kam `TASK-135` nach `main` und änderte dieselben Dateien und Regeln. `main` ist in den Arbeitsbranch geführt, die Spec um die Etappen ergänzt: Der Vorschlag bringt sie mit, sie sind vor dem Starten änderbar wie im Wizard.
- Am freigegebenen Verhalten ändert sich nichts: Das Spiel zählt und beendet, eine neue Quest startet der Spieler.

### Open

- Siehe Kopf.

## 2026-12-27 — Umgesetzt und geprüft

### Discussed

- Umsetzung in eigener Session, danach gegen Spec und Regeln geprüft und mit dem neuesten `main` zusammengeführt.
- Tests auf diesem Stand: Backend 3367 bestanden, 10 übersprungen (LM Studio); Tools 193; Frontend 655; mypy, tsc, oxlint und Build ohne Befund.
- Im Browser mit echtem Backend und nachgebildetem Modell durchgespielt, 1280 und 390 px: Ende erledigt und gescheitert, Vorschlag, anderer Vorschlag, Ändern, Abbrechen, Starten, Weiterspielen ohne Quest, Aufgeben, Spiel ohne Quest, Modellausfall, laufender Zug, Welt-Tracking aus, Quests aus. Kein Zug fragt mehr nach einer nächsten Quest.
- Bei der Umsetzung entschieden: Ist das Welt-Tracking aus, sperrt die Seite „Ziele“ auch „Starten“, obwohl das Backend es erlaubt. „Abbrechen“ vergisst auch die abgelehnten Titel.
- Bekannt: Bei langen Vorschlägen liegt „Starten“ unterhalb des sichtbaren Bereichs, man scrollt dorthin; am Handy rückt das Eingabefeld um die Höhe der Karte nach unten.

### Open

- Siehe Kopf.

## 2026-12-28 — In `main`

### Discussed

- Der Owner gibt den Merge frei. Merge be9079d, Backend 0.13.0 (1d694f4) und Frontend 0.11.0 (ae3983a), je ein Minor-Schritt, weil die Funktion neu ist.
- Auf diesem Stand erneut gelaufen: Backend 3367 bestanden, 10 übersprungen (LM Studio); Tools 193; Frontend 655; mypy, tsc, oxlint und Build ohne Befund.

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
