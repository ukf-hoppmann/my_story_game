# TASK-127 — Kleine Funde aus dem Audit beheben

## State

- Goal/Status: Die 13 Punkte werden einzeln mit dem Owner besprochen; Punkte 1 und 2 sind entschieden. (2026-12-26)
- Next step: Punkt 3 (Reiterleiste der Einstellungen) entscheiden. (2026-12-26)
- Open:
  - Punkt 3: Reiter in einer Zeile zum Wischen oder umbrechen? (2026-12-26)
  - Punkte 4 bis 13 besprechen (2026-12-26)
  - Eigenen Eintrag für Ziele anlegen? (2026-12-26)
  - Frage 2: Rest nach einem 20er-Fenster schon beim nächsten Zug zusammenfassen oder so lassen? (2026-12-26)
  - Frage 3: Frontend-Tests neben dem Code lassen? (2026-12-26)
  - Frage 4: Die fünf `*.d.er`-Dateien löschen? (2026-12-26)
- Decided:
  - Punkt 2: „Ziele“ bleibt stehen, Ziele kommen nach der stabilen Welt (Owner, 2026-12-26)
  - Punkt 1: Eingabefeld beheben (Owner, 2026-12-26)
  - Alle 13 Punkte einzeln der Reihe nach besprechen (Owner, 2026-12-26)
  - Sammel-Task für die kleinen Funde anlegen (Owner, 2026-12-26)
- References: Spec TASK-127_spec.md; STORY-025, TASK-112, TASK-115, TASK-117, TASK-120, TASK-121, TASK-122

State confirmed after entry 2026-12-26 — Besprechung der 13 Punkte (12ef78535fe3)

## 2026-12-26 — Anlage

### Discussed

- Bei der Umsetzung von `STORY-025` sind Kleinigkeiten aufgefallen, die zu keinem der zwölf Tasks gehörten. Der Owner möchte sie in einem Task sammeln.
- Platz: `STORY-025` ist abgeschlossen und bleibt es. Der Task hängt an `EPIC-002`, weil dort auch die übrigen Arbeiten an Spielbildschirm und Zugablauf liegen; er ist dafür nicht nötig.
- Beim Prüfen am Code: Die Kopien von `formatDateTime` aus der Liste von `TASK-121` sind schon weg und stehen deshalb nicht mehr in der Spec.

**Offene Fragen mit Empfehlung:**

1. „Ziele“ in der Navigation: entfernen, bis es eine Ansicht dafür gibt. Alternative: eine Ansicht bauen, das wäre ein eigener Task.
2. Rest nach einem 20er-Fenster: so lassen. Er tritt nur bei großem Rückstand auf, und es geht nichts verloren, der Rest kommt nur später.
3. Frontend-Tests: neben dem Code lassen. So ist es bei Vitest üblich, und alle liegen heute dort. Es braucht nur die Entscheidung des Owners, weil die Testregel des Harness davon abweicht.
4. `*.d.er`-Dateien: löschen. Sie liegen in `__pycache__`, das sonst nicht versioniert wird, und kein Code nutzt sie.

### Decided

- Sammel-Task anlegen (Owner).

### Open

- Die vier Fragen oben.

## 2026-12-26 — Besprechung der 13 Punkte

### Discussed

Der Owner möchte die Punkte der Spec einzeln und der Reihe nach besprechen. Ablauf: erst Bedienung (1 bis 4), dann Verhalten (5 bis 7), dann Code und Doku (8 bis 13).

**Punkt 1, Eingabefeld nach dem Wechsel zu „Welt“ und zurück:** Der Text bleibt, das Feld zeigt aber nur eine Zeile. Empfehlung: beheben, kleine Änderung ohne Nachteil.

**Punkt 2, „Ziele“:** Beim Prüfen am Code gefunden: Weder ein Zug noch der Spielstart legt Ziele an. Auch das Feld „Ziele“ neben der Geschichte bleibt deshalb immer leer („Noch keine Ziele bekannt.“). Die Datenbank und der Kontext für das Modell könnten Ziele aufnehmen.

Der Owner lässt „Ziele“ stehen: Ziele gehören zu den nächsten Aufgaben, sobald die Welt stabil ist. Der Platzhalter wird dann gefüllt; Ausblenden würde sich nicht lohnen. Verworfen: ausblenden.

**Punkt 3, Reiterleiste der Einstellungen auf schmalen Bildschirmen:** Am laufenden Frontend nachgestellt. Ursache: Die Einstellungsseite darf nicht schmaler werden als ihr Inhalt, deshalb greift das vorhandene seitliche Wischen der Reiterleiste nicht. Zwei Möglichkeiten im Vergleich (Browser, 420 px):

| | Vorteil | Nachteil |
|---|---|---|
| A: eine Zeile zum Wischen | braucht wenig Platz, in der Reiterleiste schon so vorgesehen | hintere Reiter sind erst nach dem Wischen zu sehen |
| B: Reiter umbrechen | alle Reiter sofort sichtbar | drei Zeilen hoch, wirkt unruhig |

Empfehlung: A. Dabei gemessen: Mit A passt die Seite bei 420 px bis auf 2 px bei „Bildstil“; bei 360 px sind „Modelle“, „Aufgaben“, „Optionen“, „Bildstil“ und „Direktiven“ noch 16 bis 62 px zu breit. Das gehört mit behoben.

### Decided

- Punkt 1: beheben (Owner).
- Punkt 2: „Ziele“ bleibt unverändert stehen (Owner). Ziele werden als eine der nächsten Aufgaben umgesetzt, sobald die Welt stabil ist.

### Open

- Punkt 3: A oder B.
- Punkte 4 bis 13.
- Einen eigenen Eintrag für Ziele anlegen? Es gibt noch keinen; Vorschlag am Ende der Besprechung.
