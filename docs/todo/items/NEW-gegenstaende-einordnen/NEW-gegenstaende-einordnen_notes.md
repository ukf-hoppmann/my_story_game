# NEW-gegenstaende-einordnen — Nur eigenständige Gegenstände speichern

## State

- Goal/Status: Geplant, noch nicht freigegeben. (2026-12-25)
- Next step: Owner gibt Plan und Regeltext frei, dann Umsetzung. (2026-12-25)
- Open:
  - Regeltext für `story-turn` Regel 4, siehe Spec (Vorschlag, 2026-12-25)
  - Ob das Modell richtig einordnet, zeigt erst das nächste Testspiel (2026-12-25)
- Decided:
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec NEW-gegenstaende-einordnen_spec.md; STORY-024, TASK-104 (Vorschläge V3 und V4), TASK-095, TASK-100, TASK-102

State confirmed after entry 2026-12-25 — Anlage aus dem ersten Testspiel (e369771e9c3b)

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
