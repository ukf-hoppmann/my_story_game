# NEW-quest-schwierigkeit — Quests schwieriger machen: Versuche können misslingen

## State

- Goal/Status: Idee des Owners aufgenommen, noch nichts im Detail entschieden. (2026-12-31)
- Next step: Die offenen Fragen mit dem Owner klären, danach die Spec schreiben. (2026-12-31)
- Open:
  - Wofür wird gewürfelt? (2026-12-31)
  - Woran erkennt das Spiel einen Versuch? (2026-12-31)
  - Wie hoch ist die Wahrscheinlichkeit, und wovon hängt sie ab? (2026-12-31)
  - Wie verträgt sich ein misslungener Versuch mit `TASK-108`? (2026-12-31)
  - Welche Bausteine gibt es, und wann gilt „Abschluss verhindern“? (2026-12-31)
- Decided:
  - Story unter `EPIC-002`, nicht erforderlich, Priorität Normal (Owner, 2026-12-31)
- References: EPIC-002, STORY-026, TASK-080, TASK-108, TASK-134

State confirmed after entry 2026-12-31 — Anlage (75024ac589b0)

## 2026-12-31 — Anlage

### Discussed

Anlass: Der Owner möchte, dass Quests nicht immer so schnell erledigt sind. Seine Idee: eine Wahrscheinlichkeit, dass bei der Erfüllung etwas schiefläuft, insgesamt strengere Prompts und mehr Bausteine, um die Prompts gezielter anzupassen. Seine Beispiele: „Versuch geht schief“, „erfolgreicher Versuch“, „Quest-Abschluss verhindern“.

Stand im Code (Backend 0.15.5):

- Der Prompt `story_generation` verlangt: „Was der Spieler als Handlung nennt, geschieht in diesem Abschnitt“ (`TASK-108`). Wer den Abschluss als Handlung eingibt, bekommt ihn also meistens.
- Bei offener Hauptquest hängt `GenerateStory` immer denselben Zusatz `main_quest_narration` an. Er sagt „Halte sie erreichbar“, aber nichts über Schwierigkeit oder Fehlschläge.
- Im Zug gibt es keinen Zufall. Die Einstellung `challenge` wirkt nur als Beschreibung im Prompt.

Vorschlag für die Bausteine (Namen vorläufig):

| Baustein | Wann | Was er der KI sagt |
|---|---|---|
| Versuch geht schief | Wurf misslungen | Der Versuch scheitert nachvollziehbar, hat Folgen, und ein anderer Weg bleibt offen |
| Teilerfolg (Zusatz der KI, nicht vom Owner) | Wurf knapp | Es klappt, kostet aber etwas oder schafft ein neues Problem |
| Versuch gelingt | Wurf gelungen | Dieser Schritt gelingt, nicht gleich die ganze Quest |
| Abschluss verhindern | Quest ist noch zu jung | Die Figuren kommen voran, die Etappe wird noch nicht fertig |

Empfehlungen zu den offenen Fragen:

- Wofür würfeln: nur für Versuche, die eine Etappe abschließen würden. Türen öffnen und Gespräche bleiben ohne Würfel.
- Versuch erkennen: Bei offener Quest in jedem Zug vorab würfeln und den Baustein als Bedingung formulieren („Falls die Figur hier eine Etappe abschließen will, dann …“). Dafür: kein weiterer Modellaufruf. Dagegen: Das Modell muss die Bedingung richtig erkennen. Alternative: ein eigener Aufruf, der die Eingabe vorher einordnet; genauer, macht aber jeden Zug langsamer.
- Wahrscheinlichkeit: an `challenge` koppeln und nach jedem Fehlschlag senken, damit niemand festhängt. Dafür müsste das Spiel festhalten, dass ein Versuch misslungen ist.
- `TASK-108`: Ausnahme für gewürfelte Versuche. Die Figur versucht es, das Ergebnis ist offen.

### Decided

- Story so anlegen: unter `EPIC-002`, nicht erforderlich, Priorität Normal, die offenen Fragen in die Notizen (Owner).

### Open

- Alle Fragen aus dem Kopf; die Empfehlungen sind noch nicht entschieden.
