# TASK-109 — Schauplatzwechsel erkennen und Figuren mitnehmen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.11). (2026-12-26)
- Next step: Im zweiten Testspiel ansehen, ob das Modell den neuen Schauplatz nennt (`TASK-104`). (2026-12-26)
- Open:
  - Ob das Modell den neuen Schauplatz nennt, zeigt erst das Testspiel (2026-12-25)
  - Figur ohne jede Ortsangabe beim Wechsel: im nächsten Testspiel beobachten (2026-12-25)
- Decided:
  - Plan und Regeltext freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec TASK-109_spec.md; STORY-024, TASK-104 (Vorschläge V2a bis V2c), TASK-055, TASK-102

State confirmed after entry 2026-12-26 — Abgeschlossen (97ad4b8d8715)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): Der Aufruf für Figuren und Orte legte den neuen Ort an. Der gleichzeitige Aufruf für Beziehungen kannte ihn nicht, nannte weiter den alten Schauplatz und entfernte bei allen Figuren den alten Aufenthaltsort ohne neuen. Die feste Regel ließ deshalb den alten stehen.
- Kernfrage 1: Woher kommt der Schauplatz?

| Weg | Für | Gegen |
|---|---|---|
| V2a: aus dem Aufruf für Figuren und Orte (Empfehlung) | kennt den neuen Ort, kostet keine Zeit | dieser Aufruf wird etwas länger |
| V2b: Aufrufe nacheinander | sauberste Eingabe | geschätzt 20 bis 40 s mehr je Zug |
| V2c: erster neuer Ort wird Schauplatz | ohne Modell | rät, sobald ein Ort nur gesehen wird |

- Kernfrage 2: Was gilt für eine Figur, die ihren Ort verliert und keinen neuen bekommt? Empfehlung: Sie folgt dem Schauplatz, wenn er ein anderer Ort ist. Das Modell hat selbst gesagt, dass sie weg ist; der alte Ort wäre sicher falsch. Ist der Schauplatz der alte Ort, bleibt alles wie bisher.
- Dasselbe gilt, wenn der neue Ort genannt ist, sich aber nicht auflösen lässt. Bei drei Aufrufen nennt der Beziehungs-Aufruf ihn nur beim Namen, und der weicht leicht ab.
- Nicht aufgenommen: Figuren mitnehmen, zu denen das Modell nichts sagt. Das wäre geraten; jemand kann zurückbleiben. Im Testspiel kam der Fall nicht vor.
- Verhältnis zu `llm-integration` §6a („the scene MUST NOT be derived from any entity's location“): kein Widerspruch. Hier folgt der Ort einer Figur dem Schauplatz, nicht umgekehrt.
- Die Orts-Regeln aus Backend 0.6.10 (`TASK-055`) bleiben; sie verhindern Stellen im Raum als Orte, nicht den fehlenden Wechsel.

### Decided

- Der Owner hat Anlegen und Planen beauftragt (2026-12-25).
- V2b wird nur geprüft, wenn V2a im nächsten Testspiel nicht reicht (Empfehlung, Freigabe offen).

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

- `scene` gehört jetzt zum Aufruf für Figuren und Orte, der auch den Abschnitt `[scene]` bekommt. Neuer Baustein `FollowScene`, Log-Grund `followed_scene`.
- Nachgespielt mit den geloggten Antworten des ersten Testspiels: Mit den alten Antworten bleibt Zug 8 am alten Ort, denn der Schauplatz fehlt darin. Nennt der Aufruf für Figuren und Orte den neuen Ort, wechseln Schauplatz und alle drei Figuren. Dieser Schauplatz war von Hand eingesetzt.
- Tests: Backend 2177 bestanden, 10 übersprungen (brauchen LM Studio); Tools 187 bestanden.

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
