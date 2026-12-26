# NEW-ziele — Ziele im Spiel erkennen, anzeigen und abschließen

## State

- Goal/Status: Angelegt; wartet auf die stabile Welt (`STORY-024`). (2026-12-26)
- Next step: Nach `STORY-024` mit dem Owner besprechen, wie Ziele entstehen und enden. (2026-12-26)
- Open:
  - Wie entstehen Ziele: nur aus der Geschichte, auch vom Spieler angelegt? (2026-12-26)
  - Wann gilt ein Ziel als erledigt, gescheitert oder aufgegeben? (2026-12-26)
  - Wessen Ziele zeigt die Oberfläche, und was bleibt verborgen? (2026-12-26)
- Decided:
  - Story anlegen; umgesetzt wird sie, sobald die Welt stabil ist (Owner, 2026-12-26)
- References: TASK-127, STORY-024, TASK-049

State confirmed after entry 2026-12-26 — Anlage (35a76bb63cdc)

## 2026-12-26 — Anlage

### Discussed

- Anlass ist Punkt 2 in `TASK-127`: „Ziele“ in der Navigation hat keine Funktion, und das Feld „Ziele“ neben der Geschichte bleibt immer leer. Der Owner lässt beides als Platzhalter stehen, weil Ziele zu den nächsten Aufgaben gehören.
- Stand im Code (Backend 0.9.3): Datenmodell, Speicherung und der Kontext für die Erzählung kennen Ziele. Weder Spielstart noch Züge legen welche an.
- `llm-integration` §6a verlangt heute, dass die erste Extraktion keine Ziele liefert. Sollen Ziele schon beim Spielstart entstehen, braucht das eine Regeländerung mit Freigabe des Owners.
- Sichtbarkeit: Für verdeckte Ziele gibt es das Feld `Visibility`; das Befüllen ist Thema von `TASK-049`.

### Decided

- Story unter `EPIC-002`, nicht erforderlich, abhängig von `STORY-024` (Owner).

### Open

- Siehe Kopf.
