# TASK-102 — Feste Regeln gegen Unnötiges und Widersprüche

## State

- Goal/Status: Plan und Regeltext liegen zur Freigabe vor, nichts umgesetzt. (2026-12-25)
- Next step: Entscheidung des Owners, danach Umsetzung nach `TASK-101`. (2026-12-25)
- Open:
  - Regeltext für `story-turn` Regel 4 und Halbsatz in `llm-integration` §6a (2026-12-25)
  - Kriterium 5 vereinfachen: Aufenthaltsort einer Figur nur zusammen mit einem neuen entfernen? Empfohlen (2026-12-25)
  - Kriterium 1 auch für gleiche Beziehungen? Empfohlen (2026-12-25)
  - Verbrauchter Gegenstand und gleichnamiger neuer im selben Zug: neu anlegen, als weiteres Kriterium? Empfohlen (2026-12-25)
- Decided: —
- References: Spec TASK-102_spec.md; STORY-024, TASK-101, TASK-083, TASK-098, TASK-100

State confirmed after entry 2026-12-25 — Planung mit den geloggten Antworten (c5e0e8c5cd71)

## 2026-12-25 — Planung mit den geloggten Antworten

### Discussed

Treffer der geplanten Regeln in den 7 geloggten Antworten (Züge 5 bis 10, einer doppelt):

| Regel | Treffer |
|---|---|
| Gleicher Fakt noch aktiv | 4 von 29 neuen Fakten; 2 weitere wurden im selben Vorschlag entfernt und neu angelegt |
| Gleiche Beziehung | 3 in einem Zug (Bekanntschaften) |
| Handle im gespeicherten Text | in allen 7 Antworten, am Ende auch in allen 7 neuen Fakten eines Zugs |
| Körperteil als Gegenstand | 3 im ganzen Spiel (Züge 2 und 3, nicht geloggt) |
| Stilllegen trotz Update | 1 |
| Aufenthaltsort ohne neuen entfernt | 2, beide falsch; danach stand zwei Züge lang keine Figur an einem Ort |

**Aufenthaltsort (Kriterium 5)**

- Das Kriterium sagt „solange sie im Zug vorkommt“. Das unterscheidet nicht: Wer weggeht, kommt im Zug auch vor. Die Freigabe kennt die Erzählung außerdem nicht.
- Option A: nie ohne neuen Ort entfernen. Einfach; wer mit unbekanntem Ziel geht, behält den letzten bekannten Ort. Empfohlen.
- Option B: das Modell ausdrücklich angeben lassen, dass die Figur weg ist. Genauer, aber ein weiteres Feld für einen seltenen Fall.

**Körperteile**

- Alle drei Fälle haben dieselbe Form: Figurenname im Genitiv und ein Körper- oder Gestenwort. Eine Regel auf den ganzen Namen lässt Eigentum und Artefakte wie „Auge des Drachen“ in Ruhe. Eine reine Wortliste ohne Figur wurde verworfen, weil sie solche Artefakte träfe.

**Verbraucht und gleichnamig neu**

- Heute wird der neue Gegenstand auf den verbrauchten umgeleitet und verschwindet mit ihm. Vorschlag: Was derselbe Zug gültig verbraucht, zählt nicht mehr als vorhanden.

**Regelkonflikt**

- `llm-integration` §6a verbietet, am Spielstart Figuren im Namen des Modells zu ändern, außer beim Seed-Abgleich. Die gemeinsame Freigabe bereinigt aber auch dort (Zustände, Texte). Kleinste Änderung: „and by the shared approval (§6)“ ergänzen. Alternative: Spielstart ausnehmen; dann bleiben die momentanen Zustände des Anfangs stehen.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.
