# NEW-steckbrief-auswahl — Steckbrief: Geschlecht als Auswahl, keine falschen Werte vom Modell

## State

- Goal/Status: Umgesetzt und getestet auf dem Arbeitsbranch, wartet auf Bestätigung. Mit echtem Modell nicht geprüft. (2026-12-26)
- Next step: Owner bestätigt und entscheidet über den Merge nach `main`, am besten vor dem zweiten Testspiel. (2026-12-26)
- Open:
  - Reicht der geschärfte Prompt gegen Stimmungen in den Charakterzügen? Sonst füllt das Feld nur noch der Nutzer; zeigt das Testspiel (`TASK-104`) (2026-12-26)
- Decided:
  - Alle fünf Punkte wie vorgeschlagen, vor dem zweiten Testspiel (Owner, 2026-12-26)
  - Geschlecht als Auswahl mit männlich, weiblich, divers (Owner, 2026-12-26)
  - Alter bleibt Freitext (Owner, 2026-12-26)
- References: Spec NEW-steckbrief-auswahl_spec.md; STORY-024, TASK-080, TASK-104, TASK-105, TASK-106, TASK-107

State confirmed after entry 2026-12-26 — Umsetzung (8715bdb73fe7)

## 2026-12-26 — Steckbrief nach dem ersten Blick im Spiel

### Discussed

- Anlass: Der Owner sieht im Formular einer Spielerfigur „er“ als Geschlecht und „player“ unter „Rolle und Herkunft“. Unter „Eigenschaften“ stehen zwei Stimmungen.
- Vermutete Ursachen, aus dem Code gelesen und nicht am Log geprüft:
  - Der Prompt sagt „beim Geschlecht reicht ein ‚er‘ oder ‚sie‘“; das Modell übernimmt das Fürwort wörtlich.
  - Der Weltausschnitt nennt je Figur `Rolle: player` oder `Rolle: neutral`; das Feld hieß im Prompt „Rolle und Herkunft“.
  - Der Prompt verbietet Stimmungen in den Charakterzügen schon, nennt aber keine Beispiele.
- Folge: Kein Zug ändert ein ausgefülltes Feld. Ein falscher Wert bleibt also stehen, bis der Nutzer ihn korrigiert.

**Alter: Zahl oder Freitext?**

| Weg | Für | Gegen |
|---|---|---|
| Freitext (Empfehlung) | passt zu dem, was Erzählungen nennen: „Mitte 30“, „uralt, wirkt wie 40“ | nicht auswertbar |
| Zahl | eindeutig, prüfbar | das Modell müsste raten oder das Feld leer lassen; das Spiel rechnet nirgends damit |

- Für eine spätere Altersgrenze (`TASK-080`) passt eine eigene Auswahl wie Kind, Jugendlich, Erwachsen besser als eine Zahl.

**Stimmungen in den Charakterzügen**

- Vorschlag: erst den Prompt mit Beispielen und Gegenbeispielen schärfen. Reicht das nicht, füllt nur noch der Nutzer das Feld. Der Nachteil davon wäre, dass Nebenfiguren bis `TASK-107` keine Charakterzüge hätten.

### Decided

- Geschlecht als Auswahl (Owner, 2026-12-26).
- Task anlegen und alle fünf Punkte umsetzen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec. Festlegungen dabei:
  - Das Antwortschema lässt beim Geschlecht nur die drei Wörter oder null zu, wie schon bei der Art eines Gegenstands. Ein Anbieter, der das Schema nicht erzwingt, könnte mit „er“ den ganzen Aufruf scheitern lassen; LM Studio, Groq (`gpt-oss`) und Gemini bekommen das Schema streng.
  - Für andere Figuren als die Spielerfigur steht im Weltausschnitt gar keine Rolle mehr, auch nicht „neutral“. Sonst wäre nur ein technisches Wort gegen ein anderes getauscht.
  - Ein schon gespeichertes „player“ wird nicht nachträglich entfernt. Ein gespeichertes „er“ gilt beim Laden als leer, und ein Zug kann das Feld wieder füllen.
- Geprüft: Backend mit PostgreSQL 16, Frontend, Typprüfung und Lint; das Formular in breiter und schmaler Ansicht im Browser. Nicht geprüft: ob ein echtes Modell jetzt weniger Stimmungen einträgt.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.
