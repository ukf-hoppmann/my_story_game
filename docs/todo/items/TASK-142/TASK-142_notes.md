# TASK-142 — Figur vergisst Wissen durch die Handlung

## State

- Goal/Status: Eine Figur vergisst einen Fakt, weil die Erzählung es zeigt; umgesetzt, geprüft und in `main` (Backend 0.15.3), wartet auf Bestätigung. (2026-12-31)
- Next step: Owner probiert es im Testspiel zusammen mit `TASK-096` aus und bestätigt. (2026-12-31)
- Open:
  - Ob das echte Modell Vergessen von Verschweigen unterscheidet, zeigt erst das Spiel (2026-12-31)
- Decided:
  - Plan und zwei Regeltexte freigegeben; Umsetzung in neuer Session mit Sonnet, vor `TASK-103` (Owner, 2026-12-31)
  - Eigener, späterer Task; `TASK-096` ist das Aufräumen (Owner, 2026-12-30)
- References: Spec TASK-142_spec.md; TASK-096, TASK-049, STORY-022; Branch claude/task-142-figur-vergisst

State confirmed after entry 2026-12-31 — Prüfung und Merge (ef0ea4f2ee56)

## 2026-12-30 — Aus TASK-096 ausgegliedert

### Discussed

- Die Spec entstand als erster Plan für `TASK-096`. Der Owner meinte dort aber das Verschwinden von unwichtig Gewordenem. Abwägungen (erneutes Lernen, Sichtbarkeit, Wissende im Weltausschnitt) stehen in den Notizen von `TASK-096`, Eintrag „Planung“.

### Decided

- Als eigener Task behalten (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Plan nach TASK-096 geprüft

### Discussed

- Der Plan gilt weiter; `forgotten_at` setzt noch immer nichts. Ergänzt ist das Zusammenspiel mit dem Aufräumen.
- Reihenfolge mit `TASK-103`: beide ändern dasselbe Antwortschema, also nacheinander. Empfehlung: dieser Task zuerst, weil `TASK-103` erst eine Messung braucht.

### Open

- Siehe Kopf.

## 2026-12-31 — Freigabe

### Decided

- Plan und beide Regeltexte freigegeben; Umsetzung in neuer Session mit Sonnet, ohne Merge nach `main` (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec, auf dem Branch `claude/task-142-figur-vergisst`. Kein zusätzlicher Modellaufruf, keine Änderung an Datenbankschema, API-Verträgen oder Frontend.
- Gelaufen: Backend-Tests mit PostgreSQL (3643 bestanden, 10 übersprungen: Tests mit echtem LM Studio), Tool-Tests (225), mypy, Anzeige-Tests der Welt-Ansicht (50). Nicht geprüft: ein echtes Modell und die Oberfläche von Hand.
- Einzelheiten, die die Spec offen ließ: Der Weltausschnitt nennt als Wissende nur Figuren aus dem Register (sonst stünde eine interne ID im Prompt). Wird dasselbe Vergessen in einem Vorschlag doppelt genannt, fällt das zweite als „nicht (mehr) bekannt“ weg. Das Log-Werkzeug hat eine Erklärung für den neuen Fehlercode bekommen.

### Open

- Die letzten Züge und die Zusammenfassung enthalten das Vergessene weiter (Risiko aus der Spec).

## 2026-12-31 — Prüfung und Merge

### Discussed

- Prüfung in der Planungs-Session: Code, Regeltexte und Tests passen zur Spec, keine Befunde.

### Decided

- Nach `main` gemergt (Owner), Merge c0640a5, Release Backend 0.15.3.

### Open

- Siehe Kopf.
