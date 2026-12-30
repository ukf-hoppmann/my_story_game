# TASK-138 — Spielstart nutzt dieselbe Extraktion wie ein Zug

## State

- Goal/Status: In progress; umgesetzt und in `main` (Backend 0.14.1), Kriterium 6 offen. (2026-12-30)
- Next step: Owner macht mindestens drei Spielstarte mit dem echten Modell. (2026-12-30)
- Open:
  - Kriterium 6: mindestens drei Spielstarte mit dem Extraktionsmodell des Owners, nicht geprüft. (2026-12-30)
- Decided:
  - Regeländerungen aus der Spec und Umsetzung freigegeben, in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Der Start läuft wie ein Zug: erst Story, dann die geteilte Extraktion (Owner, 2026-12-30)
  - Bestehendes wiederverwenden, Aufbau nach dem Composite-Muster (Owner, 2026-12-30)
  - Umsetzungsentscheidungen siehe Eintrag „Umsetzung“ (2026-12-30)
  - Merge nach `main` vor der Prüfung von Kriterium 6 (Owner, 2026-12-30)
- References: Spec TASK-138_spec.md; TASK-139, TASK-049, TASK-055, TASK-096

State confirmed after entry 2026-12-30 — Prüfung und Merge (fd6ab8124e1f)

## 2026-12-30 — Anlage und Planung

### Discussed

- Anlass war der Regelkonflikt in `TASK-049`. Der Owner ging davon aus, dass der Start schon wie ein Zug läuft: erst Story, dann drei Extraktionen gleichzeitig. Codebefund: Der Start hat einen einzigen eigenen Aufruf; `TASK-055` hatte ihn ausdrücklich ausgenommen.
- Erwogen: (a) Start-Extraktion behalten und ebenfalls teilen, (b) die Zug-Extraktion mit leerer Welt nutzen. (a) hielte zwei Prompts und Schemas parallel; (b) hat einen Weg und passt zur Freigabe, die schon so arbeitet. Empfehlung und Plan: (b).
- Reiner Zug-Prompt oder kurzer Zusatz für die Eröffnung: Der Zug-Prompt verlangt nicht, dass jede Figur einen Aufenthalt bekommt, und nennt den Erzähler („Ich“) nicht. Empfehlung: ein kurzer Zusatz, der nur den Unterschied nennt.
- Titelvorschlag: kommt heute aus der Start-Extraktion; Empfehlung: mit der Eröffnung, kein eigener Aufruf.

### Decided

- Task anlegen, `TASK-049` davon abhängig machen, planen (Owner).
- Composite-Muster einhalten, Vorhandenes wiederverwenden (Owner).

### Open

- Regeltexte, siehe Spec.

## 2026-12-30 — Freigabe

### Discussed

- Open from 2026-12-30 (Freigabe der Regeltexte) resolved: Der Owner hat sie freigegeben.

### Decided

- Regeländerungen wie in der Spec; Umsetzung je Task in einer neuen Session mit Sonnet, `TASK-138` zuerst (Owner).

### Open

- Nichts.

## 2026-12-30 — Umsetzung

### Discussed

- Ersatztitel: `default_run_title` liegt jetzt bei der Eröffnung (`story_initialization.py`); `GenerateInitialStoryState` setzt ihn bei leerem Titel.
- Zusatz zur Eröffnung: steht hinter den Aufgabentexten der Teile und vor der Option; ein Zug schickt unveränderte Prompts (per Test festgehalten).
- Fehler der Extraktion: mit Modellursache wie bisher (`invalid_model_response` oder `model_failure`), sonst `invalid_configuration`; immer Stufe `world_extraction`.
- Wiederholung: wie im Zug. Bei `parts = 1` wird der eine Aufruf nicht wiederholt, bei 2 oder 3 ein gescheiterter Teil einmal.
- Vorhandene Datenbank: lädt weiter; der alte Eintrag `worldstate_initialization` bleibt ungenutzt stehen und ist im Prompt-Editor noch sichtbar.
- Geprüft mit nachgebildetem Modell: Backend- und Tool-Tests, mypy, Spielstart über die API mit `parts` 1, 2, 3 auf einer von der alten Version befüllten Datenbank.

### Decided

- Task bleibt „In progress“, bis Kriterium 6 mit dem echten Modell geprüft ist (Vorgabe aus dem Auftrag).

### Open

- Kriterium 6, nicht geprüft.

## 2026-12-30 — Prüfung und Merge

### Discussed

- Ergebnis in der Planungs-Session geprüft: Code, Regeltexte und Tests passen zur Spec. Empfehlung war, vor dem Merge mit dem echten Modell zu testen.

### Decided

- Merge nach `main` zusammen mit `TASK-139` vor diesem Test (Owner). Der Status bleibt „In progress“.

### Open

- Kriterium 6, nicht geprüft; besonders auf dauerhafte Fakten aus der Eröffnung achten.
