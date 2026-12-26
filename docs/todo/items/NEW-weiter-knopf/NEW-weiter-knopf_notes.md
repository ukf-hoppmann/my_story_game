# NEW-weiter-knopf — Weiter-Knopf: die Geschichte ohne eigene Eingabe fortsetzen

## State

- Goal/Status: Geplant, Spec geschrieben, noch nichts umgesetzt. (2026-12-26)
- Next step: Owner gibt Plan, Wortlaut der Anweisung und zwei Regeltexte frei. (2026-12-26)
- Open:
  - Freigabe von Plan, Wortlaut und Regeltexten (2026-12-26)
- Decided:
  - Die eigene Figur darf beim Weitererzählen Kleinigkeiten tun (Owner, 2026-12-26)
  - Task anlegen und planen (Owner, 2026-12-26)
- References: Spec NEW-weiter-knopf_spec.md; TASK-108 (Anlass), TASK-104, STORY-016, STORY-017

State confirmed after entry 2026-12-26 — Anlage und Planung (5e0a51c483fd)

## 2026-12-26 — Anlage und Planung

### Discussed

Anlass: Im zweiten Testspiel endete ein Abschnitt mit der Frage der Spielerfigur (`TASK-108`). Der Owner möchte in so einem Fall einfach weitererzählen lassen.

**Wie ein Zug ohne Eingabe dargestellt wird**

| Weg | Für | Gegen |
|---|---|---|
| Eigener Zug ohne Eingabe (Empfehlung) | keine erfundene Aussage im Verlauf, eigene Anweisung an das Modell | Domäne, Datenbank, API und Oberfläche ändern sich |
| Fester Text „Erzähl weiter“ | nur Oberfläche | steht als Aussage des Spielers im Verlauf, in späteren Zügen und in der Zusammenfassung |

**Wie „keine Eingabe“ gespeichert wird**

| Weg | Für | Gegen |
|---|---|---|
| `NULL` (Empfehlung) | vorhandene Prüfung auf nichtleeren Text bleibt, ein versehentlich leerer Text bleibt ein Fehler | jeder Leser muss den Fall kennen |
| Leerer Text | keine neue Art von Wert | nicht von einem Versehen zu unterscheiden |
| Eigene Spalte für die Art der Eingabe | ausdrücklich | zwei Felder, die zusammenpassen müssen |

**Wo die Anweisung steht:** als eigener Prompt-Eintrag, damit sie in den Einstellungen bearbeitbar ist und beim Start in vorhandene Datenbanken nachgetragen wird. Ein zweiter vollständiger Erzähl-Prompt ist verworfen: Er würde den Text in sechs Dateien verdoppeln.

**Spielerfreiheit:** Die Vorgabe `strict` verbietet jede Handlung ohne Eingabe. Der Owner erlaubt Kleinigkeiten, die Anweisung nennt deshalb die Ausnahme ausdrücklich. Vorschlag für die Grenze: höchstens ein kurzes Wort, keine Entscheidung, nichts Neues.

### Decided

- Kleinigkeiten sind erlaubt (Owner, 2026-12-26).

### Open

- Siehe Kopf.
