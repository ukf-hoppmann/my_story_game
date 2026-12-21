# TASK-094 — Verlust von Gegenständen durch die Extraktion vorschlagen

## State

- Goal/Status: Umgesetzt (Schema, Freigabe, Prompts, Werkzeuge, Docs); Tests grün; Wirkung mit echtem Modell nicht gemessen; vom Owner bestätigt, abgeschlossen. (2026-12-21)
- Next step: Messen (Vergleichs-Tool mit echten Logs und Modell) und die Prompts bei Bedarf nachschärfen. (2026-12-21)
- Open:
  - Messung mit dem Vergleichs-Tool steht aus: Log leer, kein Modell erreichbar (2026-12-21)
  - Die fünf älteren Varianten unter `prompts/story.base/others/` tragen die neue Regel nicht (wie bei `TASK-092`) (2026-12-21)
  - Ziele mit Bezug auf eine nicht aktive Entität und die Sperre der gesteuerten Figur (aus `TASK-093`) (2026-12-21)
- Decided:
  - Neues Feld in der Zug-Ausgabe des Modells für verbrauchte oder zerstörte Gegenstände; die Freigabe prüft jeden Eintrag und führt ihn als `DeactivateEntity` aus (Owner, 2026-12-21)
  - Ablegen und Weitergeben sind ein Paar: Besitz endet und neuer Besitz oder Ort entstehen zusammen oder gar nicht, wie beim Ortswechsel (Owner, 2026-12-21)
  - Nur Gegenstände dürfen so als nicht mehr aktiv vorgeschlagen werden; Figuren, Orte, Wesen und Gruppen werden abgelehnt, ihr Tod oder ihre Zerstörung kommt später (Owner, 2026-12-21)
  - Beim Ablegen nimmt der Gegenstand den Ort der aktuellen Szene (Owner, 2026-12-21)
  - Das neue Feld verlangt wie die anderen Entfernungen einen wörtlichen Beleg (Owner, 2026-12-21)
  - Wirkung wird mit dem Vergleichs-Tool vorher und nachher gemessen (Owner, 2026-12-21)
  - Ziele mit nicht aktiver Entität und Sperre der gesteuerten Figur bleiben vorerst offen (Owner, 2026-12-21)
  - Zusatz zu `story-turn` Regel 4 und `llm-integration` §6: Weitergeben und Ablegen eines Gegenstands gelten wie ein Ortswechsel als Paar (Owner, 2026-12-21)
  - Neuer Fehlercode `deactivate_not_allowed` für alles außer Gegenständen und für Aufrufe ohne Zugnummer (2026-12-21)
- References: STORY-022, TASK-093, TASK-092, TASK-095

State confirmed after entry 2026-12-21 — Bestätigung (21caa9a69448)

## 2026-12-21 — Grundentscheidungen

### Discussed

- Heute kennt die Zug-Ausgabe `new_entities`, `entity_updates`, `added_links`, `removed_links`, `added_facts`, `removed_facts` und `scene`. Entfernungen tragen `handle` und wörtlichen Beleg (`CandidateRemoval`). Der Extraktions-Prompt regelt Ortswechsel, aber nicht den Verlust von Besitz.
- Unterbau aus `TASK-093`: `DeactivateEntity` mit Zugnummer, Sichten ohne nicht aktive Einträge, Ablehnung neuer Bezüge auf nicht aktive Entitäten.
- Schema: neues Feld (empfohlen), Erweiterung von `entity_updates` (vermischt Ändern und Deaktivieren), ohne neues Schema (löst „zerstört“ nicht).
- Ablegen: Paar wie beim Ortswechsel (empfohlen) oder jede Meldung einzeln (Gegenstand kann herrenlos und ortlos bleiben).
- Umfang: nur Gegenstände (empfohlen) oder auch Wesen und Figuren (berührt Szene, Besitz, gesteuerte Figur, Wissen).

### Decided

- Neues Feld, Paar-Behandlung, nur Gegenstände (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-21 — Vorschläge bestätigt, Plan

### Decided

- Ablegen = Ort der aktuellen Szene, Beleg verlangt, Messung mit dem Vergleichs-Tool, Randpunkte aus `TASK-093` bleiben offen (Owner, 2026-12-21).

### Discussed

- Befund beim Planen: Die Tools-Tests (`tools/tests`) prüfen, dass jeder `InvariantCode` eine deutsche Erklärung im Log-Viewer-Glossar hat. Bei `TASK-093` fehlten vier Erklärungen; nachgetragen (Branch), `main` hat den Test noch rot.
- Die Paar-Regel steht in `story-turn` Regel 4 und `llm-integration` §6 nur für den Ortswechsel; für Gegenstände braucht sie einen Zusatz.

### Open

- Siehe Kopf.

## 2026-12-21 — Umsetzung

### Discussed

- Neues Feld `deactivated_entities` (Handle und Beleg) im Kandidaten und im Draht-Schema, in Trace und Bereichsliste. Es ist wie die anderen Listen Pflicht im Schema; fehlt es in einer Modellantwort, gilt sie als ungültig (alle Test-JSONs angepasst).
- Freigabe: `ApproveWorldChanges` bekommt die Zugnummer (`sequence`), macht aus jedem Eintrag `DeactivateEntity`, lässt nur Gegenstände zu und paart entfernte und neue `possesses`/`located_in`-Beziehungen desselben Gegenstands.
- Prompts: neuer Absatz in `1.toml` und den fünf Sätzen unter `sets/`; Test über alle sechs Dateien.
- Werkzeuge: Vergleichs-Tool zählt den neuen Bereich (Kandidat und Referenz), Log-Viewer-Glossar um den neuen Code und die Ursache „Paar“ ergänzt.
- Tests: Backend 1520 bestanden (ohne PostgreSQL), Tools 173 bestanden.

### Decided

- Keine neuen Entscheidungen des Owners.

### Open

- Siehe Kopf.

## 2026-12-21 — Bestätigung

### Decided

- Der Owner bestätigt den Task als abgeschlossen und gibt den Merge auf `main` frei (Owner, 2026-12-21). Die Messung mit echten Logs und Modell steht weiter aus.
