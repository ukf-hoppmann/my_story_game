# TASK-103 — Erlaubte Handles im Antwortschema vorgeben

## State

- Goal/Status: Nur gültige Handles zur Auswahl geben; geplant. Messung mit Gemini: 0 unbekannte Verweise in den betroffenen Feldern in 10 Zügen. (2026-12-31)
- Next step: Owner entscheidet: verwerfen (Empfehlung) oder mit dem lokalen Modell nachmessen. (2026-12-31)
- Open:
  - Verwerfen oder nachmessen; die Grenze (weniger als einer je zehn Züge) ist noch nicht freigegeben (2026-12-31)
  - Vorschlag: Beziehungen, Szene und Wissende bleiben unverändert (2026-12-31)
  - Ob Groq und Gemini lange Auswahllisten annehmen; braucht Schlüssel des Owners (2026-12-31)
- Decided:
  - Der Owner hat die Task beauftragt (2026-12-24)
- References: Spec TASK-103_spec.md; TASK-083, TASK-055, TASK-142, STORY-020, STORY-022, TASK-049

State confirmed after entry 2026-12-31 — Messung am Testspiel (0628d06807df)

## 2026-12-31 — Planung

### Discussed

- Nutzen: Nach `TASK-083` hätte die Auswahl 4 von 20 verworfenen Einträgen verhindert. Die Zahl stammt von vor Register, `same_as` und geteilter Extraktion.
- Gefahr: Eine erzwungene Auswahl kann aus einem unbekannten ein falsches Handle machen; das fällt weniger auf als ein verworfener Eintrag. Empfehlung: erst messen, dann bauen.
- Kriterium 2: zwei Felder je Verweis oder alles lassen. Empfehlung: lassen; mehr Ausgabe und neue Fehlerquellen gegen wenige Fälle.
- Lesen der Antwort: streng nach der Auswahl oder offen wie heute. Empfehlung: offen, sonst könnte ein einziger falscher Verweis die ganze Antwort kosten.
- Anbieter: Groq und Gemini erst nach gelungener Probe umstellen.

### Open

- Siehe Kopf.

## 2026-12-31 — Messung am Testspiel

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`.

- Unbekannte Verweise in den Zügen: 6, alle bei den Wissenden (`known_by`), weil das Modell den Namen statt des Handles nannte.
- In den Feldern aus der Tabelle der Spec: 0 in 10 Zügen. Benutzt wurden sie selten: 3 entfernte Fakten, 1 Update, alle mit gültigem Handle.
- Nach der vorgeschlagenen Grenze (weniger als einer je zehn Züge) wäre die Task zu verwerfen. Einschränkung: Gemessen ist Gemini in einem Spiel mit einem Ort und einer Figur, nicht das lokale Modell.
- Die Wissenden nimmt die Spec ausdrücklich aus. Die Lösung dafür steht in `TASK-049`.

Empfehlung: nicht bauen. Soll wieder mit dem lokalen Modell gespielt werden, dort vorher noch einmal zählen.

### Decided

- Noch nichts.

### Open

- Verwerfen oder mit dem lokalen Modell nachmessen.
