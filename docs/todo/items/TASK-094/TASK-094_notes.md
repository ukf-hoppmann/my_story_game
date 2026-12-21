# TASK-094 — Verlust von Gegenständen durch die Extraktion vorschlagen

## State

- Goal/Status: Planung; sieben Entscheidungen getroffen, Plan wird zur Freigabe vorgelegt, nichts umgesetzt. (2026-12-21)
- Next step: Plan und den Zusatz zur Architekturregel `story-turn` Nr. 4 (Gegenstands-Paar) vom Owner freigeben lassen, dann umsetzen. (2026-12-21)
- Open:
  - Zusatz zu `story-turn` Regel 4: Weitergeben oder Ablegen eines Gegenstands gilt wie ein Ortswechsel als Paar; braucht das Ja des Owners nach Regel 8 (2026-12-21)
  - Ziele mit Bezug auf eine nicht aktive Entität und die Sperre der gesteuerten Figur (aus `TASK-093`) (2026-12-21)
- Decided:
  - Neues Feld in der Zug-Ausgabe des Modells für verbrauchte oder zerstörte Gegenstände; die Freigabe prüft jeden Eintrag und führt ihn als `DeactivateEntity` aus (Owner, 2026-12-21)
  - Ablegen und Weitergeben sind ein Paar: Besitz endet und neuer Besitz oder Ort entstehen zusammen oder gar nicht, wie beim Ortswechsel (Owner, 2026-12-21)
  - Nur Gegenstände dürfen so als nicht mehr aktiv vorgeschlagen werden; Figuren, Orte, Wesen und Gruppen werden abgelehnt, ihr Tod oder ihre Zerstörung kommt später (Owner, 2026-12-21)
  - Beim Ablegen nimmt der Gegenstand den Ort der aktuellen Szene (Owner, 2026-12-21)
  - Das neue Feld verlangt wie die anderen Entfernungen einen wörtlichen Beleg (Owner, 2026-12-21)
  - Wirkung wird mit dem Vergleichs-Tool vorher und nachher gemessen (Owner, 2026-12-21)
  - Ziele mit nicht aktiver Entität und Sperre der gesteuerten Figur bleiben vorerst offen (Owner, 2026-12-21)
- References: STORY-022, TASK-093, TASK-092, TASK-095

State confirmed after entry 2026-12-21 — Vorschläge bestätigt, Plan (4a97c95f1bbf)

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
