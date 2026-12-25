# TASK-102 — Unnötiges und Widersprüchliches ohne Modell verwerfen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.5). (2026-12-25)
- Next step: Wirkung im Testspiel `TASK-104` ansehen. (2026-12-25)
- Open:
  - Wortliste der Körperteile wirkt nur bei deutschen Namen (2026-12-25)
  - Wirkung mit echtem Modell nicht gemessen; Lauf mit den geloggten Antworten nicht möglich (2026-12-25)
  - Auch ein „Goldener Zahn“ oder eine „abgetrennte Hand“ gilt als Körperteil und wird kein Gegenstand (2026-12-25)
- Decided:
  - Verlässt eine Figur ihren Ort ohne neues Ziel, bleibt der alte Ort (Owner, 2026-12-25)
  - Gleichnamiger neuer Gegenstand neben einem verbrauchten: Umleitung bleibt (Owner, 2026-12-25)
- References: Spec TASK-102_spec.md; STORY-024, TASK-083, TASK-095, TASK-104

State confirmed after entry 2026-12-25 — Abgeschlossen (412d02c58791)

## 2026-12-25 — Ort ohne Ziel, gleichnamiger Gegenstand

### Discussed

- Ort ohne Ziel: (a) alter Ort bleibt für alle Figuren; Nachteil: Wer gegangen ist, gilt vorerst als anwesend. (b) Nur die Spielerfigur bleibt; ein Fehler des Modells lässt Nebenfiguren weiter aus der Szene fallen. Empfehlung war (a). Das ist weiter gefasst als Kriterium 5 („solange sie im Zug vorkommt“).
- Verbrauchter Gegenstand und gleichnamiger neuer im selben Zug: Empfehlung war, den neuen anzulegen.

### Decided

- Ort: (a) (Owner, 2026-12-25).
- Gleichnamiger Gegenstand: so lassen, keine Ausnahme von der Umleitung (Owner, 2026-12-25).

### Open

- Freigabe des Plans.

## 2026-12-25 — Plan freigegeben

### Discussed

- Plan für Schritt 2 mit Ergänzung von `story-turn` Regel 4 vorgelegt.

### Decided

- Plan und Regeltext freigegeben; Umsetzung in zwei Sessions nacheinander mit Sonnet, erst `TASK-101`, dann `TASK-102` (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Je Abschnitt ein Commit: Korrektur zu `TASK-101` (7eda976), Handles (925ffbc), doppelte Fakten (f24c8a9), Körperteile (2ee584c), Stilllegen (1992f50), Ort (dcfb5f1), Zusammenspiel (1e7a97d), Doku (bf16d33).
- Neue Module: `replace_handles_in_text.py`, `drop_duplicate_facts.py`, `find_body_part_items.py`, `find_items_in_use.py`, `keep_unreplaced_places.py`.
- Neue Codes: `handle_in_text`, `duplicate_fact`, `body_part_item`, `deactivation_in_use`, `place_without_replacement`.
- Mit PostgreSQL 16: Backend 2000 bestanden, 10 übersprungen (Live-LM-Studio); Tools 186 bestanden. Frontend unverändert, nicht geprüft.
- Der Commit 7eda976 entstand vor dem Installieren der Abhängigkeiten; der erste Testlauf danach (mit dieser Änderung) war grün.
- `tools/content_log_overview.py` und `tools/extraction_bench` brauchen nichts: Beide werten die Codes allgemein aus.

### Decided

- Auslegungen in der Umsetzung, nicht mit dem Owner besprochen:
  - Handles: Ein Bindestrich gehört zum Wort („e3-Tür“ bleibt). Register-Handles zählen nur in exakter Schreibweise, `local_ref` ohne Groß- und Kleinschreibung (beim Spielstart werden die Referenzen kleingeschrieben). Eckige Klammern zählen wie runde. Eine doppelt vergebene `local_ref` und eine, deren Name selbst nur aus Referenzen besteht, bleiben stehen. Ein Alias, der nach dem Ersetzen dem Label gleicht, entfällt.
  - Bliebe ein Pflichttext (Label, Zustandsname, Aussage) leer, bleibt er unverändert samt Handle und wird nicht gemeldet.
  - Doppelter Fakt: Mehrfacher Leerraum zählt als einer; Satzzeichen am Ende sind `.,;:!?…`.
  - Körperteil: Die Prüfung läuft nach der Umleitung (ein vorhandener gleichnamiger Gegenstand bleibt Ziel). Ein großgeschriebenes erstes Wort mit Eigenschaftswort-Endung gilt als Eigenschaftswort („Eiserne Hand“ fällt, auch „Silber Hand“ fiele). Bezeichnungen mit Klammerzusatz bleiben. Ein mehrteiliger Name mit gebeugtem Eigenschaftswort („des alten Fischers“ zu „alter Fischer“) wird nicht erkannt.
  - Stilllegen: Jede hinzugefügte Beziehung zählt, an beiden Enden, auch wenn sie selbst verworfen wird.
  - Ort: Ein neuer Ort zählt nur, wenn sich sein Ziel auflösen lässt.

### Open

- Siehe Kopf.

## 2026-12-25 — Durchsicht

### Discussed

- Code und Doku gegen die Spec durchgesehen, Beispiele der Wortliste einzeln geprüft. Eigener Lauf mit PostgreSQL 16: Backend 2000 bestanden, 10 übersprungen; Tools 186 bestanden.
- Folge der Regel für Körperteile: Fundstücke wie „Goldener Zahn“ oder „abgetrennte Hand“ werden ebenfalls nicht angelegt.

### Decided

- Die Auslegungen der Umsetzung passen zur Spec.

### Open

- Siehe Kopf.

## 2026-12-25 — Abgeschlossen

### Discussed

- Ergebnis und offene Punkte dem Owner vorgelegt.

### Decided

- `TASK-101` und `TASK-102` abgeschlossen, Merge auf `main` (Owner, 2026-12-25).

### Open

- Siehe Kopf.
