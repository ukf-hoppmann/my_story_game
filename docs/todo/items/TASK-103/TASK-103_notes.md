# TASK-103 — Erlaubte Handles im Antwortschema vorgeben

## State

- Goal/Status: Nur gültige Handles zur Auswahl geben; geplant, wartet auf die Messung am Testspiel und auf Freigabe. (2026-12-31)
- Next step: Owner spielt das Testspiel; danach unbekannte Verweise zählen und über Bauen oder Verwerfen entscheiden. (2026-12-31)
- Open:
  - Freigabe des Plans und der Grenze (weniger als einer je zehn Züge = verwerfen) (2026-12-31)
  - Vorschlag: Beziehungen, Szene und Wissende bleiben unverändert (2026-12-31)
  - Ob Groq und Gemini lange Auswahllisten annehmen; braucht Schlüssel des Owners (2026-12-31)
- Decided:
  - Der Owner hat die Task beauftragt (2026-12-24)
- References: Spec TASK-103_spec.md; TASK-083, TASK-055, TASK-142, STORY-020, STORY-022

State confirmed after entry 2026-12-31 — Planung (a859cb358b00)

## 2026-12-31 — Planung

### Discussed

- Nutzen: Nach `TASK-083` hätte die Auswahl 4 von 20 verworfenen Einträgen verhindert. Die Zahl stammt von vor Register, `same_as` und geteilter Extraktion.
- Gefahr: Eine erzwungene Auswahl kann aus einem unbekannten ein falsches Handle machen; das fällt weniger auf als ein verworfener Eintrag. Empfehlung: erst messen, dann bauen.
- Kriterium 2: zwei Felder je Verweis oder alles lassen. Empfehlung: lassen; mehr Ausgabe und neue Fehlerquellen gegen wenige Fälle.
- Lesen der Antwort: streng nach der Auswahl oder offen wie heute. Empfehlung: offen, sonst könnte ein einziger falscher Verweis die ganze Antwort kosten.
- Anbieter: Groq und Gemini erst nach gelungener Probe umstellen.

### Open

- Siehe Kopf.
