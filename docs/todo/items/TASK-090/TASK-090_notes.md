# TASK-090 — Neue Figuren im Zug als Akteure anlegen; Szene nur als Ort

## State

- Goal/Status: Offene Fragen geklärt, Kriterien angepasst; Plan steht aus. (2026-12-21)
- Next step: Plan zur Freigabe vorlegen, mit Satz für die Architekturregel (neutrale Rolle auch im Zug). (2026-12-21)
- Open:
- Decided:
  - Nur Figuren bekommen die neutrale Akteursrolle, wie beim Spielstart; Kreaturen und Fraktionen folgen in `TASK-081`. (2026-12-21)
  - Die Szenen-Regel (Szene = Ort, keine Figuren) gehört in diesen Task. (2026-12-21)
  - Keine Migration alter Spielstände; nur ein Testlauf vorhanden. (2026-12-21)
  - Szenen-Satz in alle sechs Prompt-Dateien (Original und Sätze); der Owner übernimmt ihn lokal per Zurücksetzen. (2026-12-21)
  - Szene im Zug wie beim Spielstart: Orte, an denen der Zug spielt, wichtigster zuerst; nur Orte. (2026-12-21)
- References: `TASK-081` (Befund Lauf `0973acad`), `TASK-091`, `TASK-079` (Relevanz der Extraktion) (2026-12-21)

State confirmed after entry 2026-12-21 — Offene Fragen geklärt (b751cb67aeaf)

## 2026-12-21 — Anlage aus TASK-081

### Discussed

- Befund aus den Logs vom 2026-12-21: Zwei Extraktionen mit plausiblem Inhalt (neuer Händler, Ort, Ware) wurden wegen `possesses_source_not_actor` abgelehnt, weil die neue Figur keine Akteursrolle hatte. Der ganze Vorschlag (9 bzw. 10 Einträge) ging verloren. Details in den Notizen zu `TASK-081`.
- Im zweiten Vorschlag standen zwei Figuren unter `scene`. Das wäre der nächste Ablehnungsgrund (`scene_not_location`).

### Decided

- Owner: Figuren jetzt, in diesem eigenen Task. Szenen-Regel gehört dazu.

### Open

- Umgang mit bestehenden Spielständen.

## 2026-12-21 — Offene Fragen geklärt

### Discussed

- Alte Spielstände: Migration (alle Figuren ohne Rolle bekommen die neutrale Rolle) oder so lassen.
- Prompt-Änderung: Es gibt sechs Fassungen des Extraktions-Prompts (Original und fünf Sätze). Die Dateien werden nur einmal in die Datenbank übernommen, eine Dateiänderung erreicht ein bestehendes Spiel also nicht.
- Wortlaut der Szene: „Ort, an dem die Spielfigur am Ende ist“ (enger) oder wie beim Spielstart „wohin die Erzählung blickt“.

### Decided

- Owner: keine Migration (b), nur ein Testlauf vorhanden.
- Owner: Satz in alle Dateien; er kümmert sich lokal darum und kann zurücksetzen, noch nicht produktiv.
- Owner: Szene wie beim Spielstart, nur Orte.
- Owner: Dass zu viel extrahiert wird (z. B. ein nur benutztes Brotmesser wird zum Besitz), ist ein eigenes Thema und gehört in `TASK-079`, nicht hierher.

### Open

- Keine.
