# TASK-036 — Leere `continuation_options` zulassen statt den ganzen LLM-Call scheitern zu lassen

## State

- Goal/Status: Offen; Ursache der abbrechenden Züge ist nicht belegt, TASK-036 deckt nur eine mögliche Ursache ab.
- Next step: Eigentümer prüft das vorhandene Log (`logs/story-game.log`) auf `model_call_failed`/`proposal_rejected` und entscheidet über die Vorschläge.
- Open:
  - Welcher Schritt eines Zugs tatsächlich scheitert: Erzählung, Extraktion, Freigabe oder Commit (2026-12-17)
  - Vorschlag A: Bei ungültiger Modellantwort den Grund (Validierungsfehler, finish_reason, Auszug der Rohantwort) auch im prod-Modus loggen (2026-12-17)
  - Vorschlag B: TASK-036 umsetzen, leere Optionen machen keinen Zug mehr kaputt (2026-12-17)
  - Vorschlag C: Expliziter, begrenzter Wiederholungsversuch bei ungültiger oder abgeschnittener Antwort, ggf. mit Fehlermeldung an das Modell; braucht Regeländerung in `llm-integration.md` (2026-12-17)
  - Vorschlag D: Messskript, das N Züge gegen LM Studio spielt und Fehlschläge je Schritt zählt (2026-12-17)
- Decided:
  - Keine Entscheidung bisher (2026-12-17)
- References: `TASK-033` (Herkunft); `TASK-042`, `TASK-055` (Extraktion); `TASK-057`/`TASK-059` (Hintergrund-Zug)

State confirmed after entry 2026-12-17 — Abbrechende Züge trotz qwen4 (5e47aeeb9a19)

## 2026-12-17 — Abbrechende Züge trotz qwen4

### Discussed

- Anlass: Der Eigentümer erlebt mit `qwen4-35b-a3b-abliterated` weiterhin Züge, die abbrechen und wiederholt werden müssen; für echte Spieler ein Ausstiegsgrund.
- Herkunft von TASK-036: Beim Abschluss von `TASK-033` aufgefallen, dass `StoryGenerationData`/`InitialStoryText` leere `continuation_options` mit `ValueError` ablehnen, strenger als `llm-integration.md` §5/§5a („MAY also contain“). Es war eine Vermutung, keine beobachtete Fehlerursache; weitere Notizen gab es nicht.
- Ein Zug hat mehrere Bruchstellen: (1) Erzählung: striktes JSON, `narration` nicht leer, mindestens eine Option, Abschneiden am Ausgabelimit (`finish_reason=length`), Zeitlimit 600 s; (2) Extraktion: großes striktes Schema, häufigster Kandidat bei lokalen Modellen; (3) Freigabe: `proposal_rejected` bei ungültigen Änderungen (unbekannte Referenzen werden seit `TASK-042`-Übergangslösung nur einzeln verworfen); (4) Commit: `revision_conflict`. Kein Schritt wird automatisch wiederholt.
- Vorhandenes Logging: Im prod-Modus schreibt der Server `logs/story-game.log` (rotierend) mit `model_call_failed` (task, error_kind, Meldung), `proposal_rejected` (reason), `revision_conflict`; die fehlgeschlagene Eingabe steht mit Art und Meldung in der Datenbank (Status `failed`). Damit ist erkennbar, welcher Schritt scheitert.
- Lücke: Bei `INVALID_RESPONSE` verwerfen die Adapter den eigentlichen Grund (`except ValueError` ohne Details, z. B. lmstudio/adapter.py); die Meldung ist generisch („keine gültige Story-Prosa“). Die Rohantwort wird nur im debug-Modus geloggt, der zugleich alle Prompts protokolliert.
- Vorschläge A–D (siehe Open), empfohlene Reihenfolge: zuerst A plus Auswertung des vorhandenen Logs, dann anhand der Daten B und/oder C; D als Maßstab, ob eine Änderung die Zuverlässigkeit wirklich verbessert.

### Decided

- Noch nichts.

### Open

- Welcher Schritt scheitert (Log-Auswertung durch den Eigentümer).
- Ob die Vorschläge A–D umgesetzt werden und in welchen Items (TASK-036 erweitern oder neue Tasks).
