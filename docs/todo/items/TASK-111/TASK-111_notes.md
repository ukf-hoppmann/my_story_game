# TASK-111 — Zustände nicht doppelt speichern

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.11). (2026-12-26)
- Next step: Nach dem zweiten Testspiel über Griffe und Haltungen entscheiden (`TASK-104`). (2026-12-26)
- Open:
  - Griffe und Haltungen gelten oft als anhaltend (13 von 45 Zuständen); erst nach dem nächsten Testspiel entscheiden (2026-12-25)
- Decided:
  - Alias-Regel gestrichen; Titel, Goal und Kriterien angepasst (Owner, 2026-12-25)
  - Plan und Regeltext freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec TASK-111_spec.md; STORY-024, TASK-104 (Vorschlag V4), TASK-101

State confirmed after entry 2026-12-26 — Abgeschlossen (2c648b7d32d8)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): Am Spielende stand zweimal derselbe Zustand doppelt da, einmal ohne und einmal mit Zusatz in Klammern. Ein Zustand stand als Alias in der Namensliste eines Gegenstands.
- Kernfrage 1: Klammerzusatz beim Vergleich immer weglassen? Empfehlung: nur, wenn einer von beiden keinen Zusatz hat. Sonst würden „gebrochener Arm (links)“ und „gebrochener Arm (rechts)“ zu einem Zustand.
- Kernfrage 2: Auch „Name (Zusatz)“ nicht mehr als Alias speichern, wie in V4 vorgeschlagen? Verworfen: Solche Aliase entstehen bei richtigen Umleitungen und sorgen dafür, dass derselbe Name im nächsten Zug sofort erkannt wird.
- Zusammengesetzte Gesten aus V4 stehen in `TASK-110`.

### Decided

- Der Owner hat Anlegen und Planen beauftragt (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Plan für alle vier Tasks mit den genauen Regelsätzen vorgelegt. Empfehlung: hier nacheinander, weil mehrere Abschnitte dieselben Dateien ändern.

### Decided

- Der Owner gibt Plan und Regelsätze frei: „Plan hier umsetzen“ (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung, Alias-Teil zurückgestellt

### Discussed

- Umgesetzt: „X“ und „X (Zusatz)“ sind beim Ergänzen und Beenden derselbe Zustand, zwei verschiedene Zusätze bleiben verschieden. Beide Doppelten aus dem Testspiel sind damit abgedeckt.
- Der Befund „Zustandsnamen landen als Aliase“ war falsch. In den geloggten Antworten war der schlechte Alias nie ein Zustand; er stand als Alias bei einem umgeleiteten neuen Eintrag.
- Folge für die freigegebene Regel „The name of a condition is not added as an alias.“: Im Testspiel hätte sie den schlechten Alias nicht verhindert. Getroffen hätte sie nur einen nützlichen, der zufällig auch als Zustand einer Figur vorkam und beim Wiedererkennen hilft.

| Weg | Für | Gegen |
|---|---|---|
| Streichen (Empfehlung) | kein belegter Nutzen, kein Schaden | ein schlechter Alias kann weiter vorkommen, bisher einer in 8 Zügen |
| Wie freigegeben umsetzen | entspricht dem Plan | verliert nützliche Namen |

- Der Satz steht deshalb vorerst nicht in `story-turn` Regel 4, und Kriterium 2 ist offen.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-25 — Alias-Regel gestrichen

### Discussed

- Der Owner folgt der Empfehlung: Die Regel hätte im Testspiel nichts verhindert und einen nützlichen Alias gekostet.

### Decided

- Alias-Regel gestrichen (Owner, 2026-12-25). Titel, Goal, Kriterien und Spec sind angepasst.

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
