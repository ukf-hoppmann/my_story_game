# TASK-110 — Nur eigenständige Gegenstände speichern

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.11). (2026-12-26)
- Next step: Im zweiten Testspiel ansehen, ob das Modell richtig einordnet (`TASK-104`). (2026-12-26)
- Open:
  - Ob das Modell richtig einordnet, zeigt erst das nächste Testspiel (2026-12-25)
- Decided:
  - Plan und Regeltext freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec TASK-110_spec.md; STORY-024, TASK-104 (Vorschläge V3 und V4), TASK-095, TASK-100, TASK-102

State confirmed after entry 2026-12-26 — Abgeschlossen (318c5e1d110f)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): 5 von 7 neuen Gegenständen waren unnötig (Geruch, Geste, drei Teile eines Buchs), einer war Kulisse. Der Prompt verbietet Gerüche und Körperliches schon; das Modell hält sich nicht daran. Einordnen kann es dagegen: Lebensdauer bei 69 von 69 Fakten, `same_as` bei 6 von 6 Einträgen passend.
- Kernfrage 1: Verbot schärfen, Wortliste ausbauen oder einordnen lassen? Empfehlung: einordnen lassen. Schärfere Verbote haben schon einmal nicht gewirkt, eine Wortliste kennt nur, was in ihr steht.
- Kernfrage 2: Umleiten oder aussortieren zuerst? Empfehlung: zuerst umleiten. Alle drei richtig umgeleiteten Gegenstände klangen dem Namen nach wie ein Teil oder eine Form des vorhandenen. Würde zuerst aussortiert, könnten Beziehungen zu ihnen verloren gehen.
- Kernfrage 3: Auch am Spielstart? Empfehlung: nein. Im letzten Spiel entstand dort kein unnötiger Gegenstand, Körperteile fängt die feste Regel ab, und der Owner wählt bei der Bestätigung ab.
- Gegenargument: „Kulisse“ kann später wichtig werden. Dann nennt die Erzählung das Ding wieder, und es wird in diesem Zug angelegt.
- Nicht aufgenommen: ein Ding trotz anderer Einordnung behalten, wenn der Vorschlag es jemandem gibt. Dafür gab es im Spiel keinen Fall.
- Aus V4 gehört hierher: Zusammengesetzte Gesten mit Bindestrich erkennt die feste Wortliste noch nicht.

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

## 2026-12-25 — Umsetzung

### Discussed

- Feld `item_type` in Schema und Prompt, Aussortieren nach der Umleitung mit Grund `not_a_thing`, Wortliste erkennt Wörter mit Bindestrich.
- Nachgespielt mit den geloggten Antworten des ersten Testspiels: Im Spiel entstanden 7 neue Gegenstände. Mit den alten Antworten sind es jetzt 6 (die Geste fällt durch die Wortliste weg), mit von Hand richtig eingesetzter Einordnung 1. Alle 3 richtigen Umleitungen bleiben erhalten.
- Ob die Antworten des Modells so ausfallen, ist damit nicht belegt.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
