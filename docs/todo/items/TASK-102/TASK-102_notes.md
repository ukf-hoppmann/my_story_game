# TASK-102 — Feste Regeln gegen Unnötiges und Widersprüche

## State

- Goal/Status: Plan und Regeltext freigegeben, nichts umgesetzt. (2026-12-25)
- Next step: Umsetzung in eigener Session, sobald `TASK-101` zusammengeführt ist. (2026-12-25)
- Open: —
- Decided:
  - Regeltext für `story-turn` Regel 4 und `llm-integration` §6a (Owner, 2026-12-25)
  - Aufenthaltsort einer Figur nur zusammen mit einem neuen entfernen (Owner, 2026-12-25)
  - Auch gleiche Beziehungen nicht doppelt anlegen (Owner, 2026-12-25)
  - Verbraucht und gleichnamig neu: der neue wird angelegt (Owner, 2026-12-25)
  - Umsetzung nach `TASK-101` in neuer Session mit Sonnet (Owner, 2026-12-25)
- References: Spec TASK-102_spec.md; STORY-024, TASK-101, TASK-083, TASK-098, TASK-100

State confirmed after entry 2026-12-25 — Freigabe (a012dff6748d)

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

## 2026-12-25 — Freigabe

### Discussed

- Vorgelegt wurden Plan, Regeltext, der Regelkonflikt am Spielstart und die Empfehlungen aus dem Eintrag „Planung mit den geloggten Antworten“.

### Decided

- Alles wie empfohlen freigegeben (Owner, 2026-12-25). Open from 2026-12-25 (Regeltext, Aufenthaltsort, Beziehungen, verbrauchter Gegenstand) resolved. Kriterien 1 und 5 sind angepasst, Kriterium 8 ist neu, der Task hängt jetzt von `TASK-101` ab.

### Open

- Keine.
