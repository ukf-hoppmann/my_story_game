# NEW-spielstart-extraktion — Spielstart nutzt dieselbe Extraktion wie ein Zug

## State

- Goal/Status: Geplant, noch nicht begonnen; Spec aktuell. (2026-12-30)
- Next step: Regeländerungen und Umsetzung durch den Owner freigeben lassen. (2026-12-30)
- Open:
  - Freigabe der Regeländerungen aus der Spec (2026-12-30)
- Decided:
  - Der Start läuft wie ein Zug: erst Story, dann die geteilte Extraktion (Owner, 2026-12-30)
  - Bestehendes wiederverwenden, Aufbau nach dem Composite-Muster (Owner, 2026-12-30)
- References: Spec NEW-spielstart-extraktion_spec.md; NEW-spielstart-hauptquest, TASK-049, TASK-055, TASK-096

State confirmed after entry 2026-12-30 — Anlage und Planung (3a49342bc5fd)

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
