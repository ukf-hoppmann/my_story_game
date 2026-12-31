# TASK-138 — Spielstart nutzt dieselbe Extraktion wie ein Zug

## State

- Goal/Status: In progress; umgesetzt und in `main` (Backend 0.14.1). Kriterium 6: einer von drei Spielstarten geprüft und in Ordnung (Gemini), einer mit Groq am Token-Limit gescheitert. (2026-12-31)
- Next step: Owner macht mindestens zwei weitere Spielstarte, am besten mit mehreren Figuren. (2026-12-31)
- Open:
  - Kriterium 6: zwei weitere Spielstarte; dauerhafte Fakten aus der Eröffnung sind noch nicht belegt (2026-12-31)
  - Bei Token-Limit die vom Anbieter genannte Wartezeit einhalten: eigene Aufgabe? (2026-12-31)
- Decided:
  - Regeländerungen aus der Spec und Umsetzung freigegeben, in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Der Start läuft wie ein Zug: erst Story, dann die geteilte Extraktion (Owner, 2026-12-30)
  - Bestehendes wiederverwenden, Aufbau nach dem Composite-Muster (Owner, 2026-12-30)
  - Umsetzungsentscheidungen siehe Eintrag „Umsetzung“ (2026-12-30)
  - Merge nach `main` vor der Prüfung von Kriterium 6 (Owner, 2026-12-30)
- References: Spec TASK-138_spec.md; TASK-139, TASK-049, TASK-055, TASK-096

State confirmed after entry 2026-12-31 — Erster Spielstart mit echtem Modell (1e70281fd4dd)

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

## 2026-12-31 — Erster Spielstart mit echtem Modell

### Discussed

Grundlage: Export vom 2026-12-31 mit den Logs von zwei Spielstarten.

| Start | Ergebnis |
|---|---|
| Groq, `gpt-oss-120b` | gescheitert: Die Eröffnung kam, die Aufrufe für Beziehungen und Fakten lehnte Groq wegen des Limits von 8000 Token je Minute ab, der Vorschlag brach mit 502 ab |
| Gemini, `gemini-3.5-flash-lite` | gelungen: Figur, Schauplatz und Aufenthalt stimmen, alle Gegenstände haben einen Platz, 1 Fakt |

- Beim Gemini-Start scheiterte ein Aufruf mit 503, der zweite Versuch gelang.
- Bei Groq folgte der zweite Versuch sofort, obwohl die Antwort eine Wartezeit von 1,5 und 6 Sekunden nannte. So konnte er nicht gelingen.
- Der eine Fakt des Gemini-Starts gilt nur für die Szene. Dauerhafte Fakten aus einer Eröffnung sind damit noch nicht belegt; die Eröffnung gab auch kaum welche her.

### Decided

- Noch nichts.

### Open

- Kriterium 6: einer von drei Spielstarten geprüft.
- Vor dem zweiten Versuch die genannte Wartezeit einhalten? Gilt für alle Aufrufe, wäre eine eigene Aufgabe.
