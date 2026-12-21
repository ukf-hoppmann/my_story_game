# NEW-figuren-als-akteure — Neue Figuren im Zug als Akteure anlegen; Szene nur als Ort

## State

- Goal/Status: Angelegt, Planung steht aus. (2026-12-21)
- Next step: Plan zur Freigabe vorlegen. (2026-12-21)
- Open:
  - Wie bestehende Spielstände mit Figuren ohne Akteursrolle behandelt werden (nachziehen oder so lassen). (2026-12-21)
- Decided:
  - Nur Figuren bekommen die neutrale Akteursrolle, wie beim Spielstart; Kreaturen und Fraktionen folgen in `TASK-081`. (2026-12-21)
  - Die Szenen-Regel (Szene = Ort, keine Figuren) gehört in diesen Task. (2026-12-21)
- References: `TASK-081` (Befund Lauf `0973acad`), `NEW-teilfreigabe` (2026-12-21)

State confirmed after entry 2026-12-21 — Anlage aus TASK-081 (fbcd7d4b690a)

## 2026-12-21 — Anlage aus TASK-081

### Discussed

- Befund aus den Logs vom 2026-12-21: Zwei Extraktionen mit plausiblem Inhalt (neuer Händler, Ort, Ware) wurden wegen `possesses_source_not_actor` abgelehnt, weil die neue Figur keine Akteursrolle hatte. Der ganze Vorschlag (9 bzw. 10 Einträge) ging verloren. Details in den Notizen zu `TASK-081`.
- Im zweiten Vorschlag standen zwei Figuren unter `scene`. Das wäre der nächste Ablehnungsgrund (`scene_not_location`).

### Decided

- Owner: Figuren jetzt, in diesem eigenen Task. Szenen-Regel gehört dazu.

### Open

- Umgang mit bestehenden Spielständen.
