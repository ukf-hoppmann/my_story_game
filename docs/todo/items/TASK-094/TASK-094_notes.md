# TASK-094 — Verlust von Gegenständen durch die Extraktion vorschlagen

## State

- Goal/Status: Planung begonnen; drei Entscheidungen getroffen, nichts umgesetzt. (2026-12-21)
- Next step: Vorschläge zu Beleg, Ort beim Ablegen und Messung bestätigen lassen, dann Plan zur Freigabe. (2026-12-21)
- Open:
  - Ob das Modell beim Ablegen immer den Ort der aktuellen Szene nimmt (Vorschlag) (2026-12-21)
  - Beleg (`evidence`) wie bei den anderen Entfernungen verlangen (Vorschlag) (2026-12-21)
  - Messung mit dem Vergleichs-Tool vorher und nachher (2026-12-21)
  - Ziele mit Bezug auf eine nicht aktive Entität und die Sperre der gesteuerten Figur (aus `TASK-093`) (2026-12-21)
- Decided:
  - Neues Feld in der Zug-Ausgabe des Modells für verbrauchte oder zerstörte Gegenstände; die Freigabe prüft jeden Eintrag und führt ihn als `DeactivateEntity` aus (Owner, 2026-12-21)
  - Ablegen und Weitergeben sind ein Paar: Besitz endet und neuer Besitz oder Ort entstehen zusammen oder gar nicht, wie beim Ortswechsel (Owner, 2026-12-21)
  - Nur Gegenstände dürfen so als nicht mehr aktiv vorgeschlagen werden; Figuren, Orte, Wesen und Gruppen werden abgelehnt, ihr Tod oder ihre Zerstörung kommt später (Owner, 2026-12-21)
- References: STORY-022, TASK-093, TASK-092, TASK-095

State confirmed after entry 2026-12-21 — Grundentscheidungen (9eda407f942e)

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
