# NEW-audit-play-aufteilen — Play-Ansicht in eigenständige Teile zerlegen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Nach `NEW-audit-frontend-regeln` planen. (2026-12-26)
- Open: nichts
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `Frontend-Web/src/routes/Play/Play.tsx`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Befund aus dem Audit (9f4c520af174)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `Play.tsx` hat 683 Zeilen, davon 582 in der Komponente `Play`. Sie erledigt mindestens sechs Aufgaben:
  1. laufenden Zug verfolgen (Abfrage alle zwei Sekunden, vier zusammenhängende Zustände)
  2. „Ab hier neu erzählen“
  3. Eingabefeld und Vorschläge
  4. Scrollposition und sichtbarer Zug
  5. gemerkte Einstellungen im Browser
  6. Anzeige von Geschichte, Welt, Chronik und Einstellungen
- Innerhalb der Datei doppelt: vier fast gleiche Navigationsblöcke (ab Zeile 364) und zwei gleiche Paare zum Laden und Speichern im `localStorage` (Zeilen 43 bis 75).
- `oxlint` warnt an zwei Stellen dieser Datei vor `setState` direkt in einem Effect. Beim Herauslösen mit auflösen.
- Größter Gewinn bei kleinstem Risiko: zuerst den laufenden Zug in einen Hook ziehen, danach die Navigation.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.
