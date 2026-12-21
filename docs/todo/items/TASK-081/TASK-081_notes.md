# TASK-081 — Neue Kreaturen und Fraktionen aus der Zug-Extraktion als Akteure anlegen

## State

- Goal/Status: Auf Kreaturen und Fraktionen eingegrenzt; Figuren und Szene sind nach `NEW-figuren-als-akteure` ausgelagert. (2026-12-21)
- Next step: Nach `NEW-figuren-als-akteure` angehen; Spielstart und Zug auf dieselben Typen bringen. (2026-12-21)
- Open:
  - Welche Rolle bekommen Kreaturen und Fraktionen (neutral wie Figuren)? (2026-12-21)
- Decided:
  - Aufteilung: Figuren jetzt in `NEW-figuren-als-akteure`, Kreaturen und Fraktionen bleiben hier, damit sie nicht verloren gehen. (2026-12-21)
  - Teil-Freigabe mit Protokoll der verworfenen Einträge als eigener Task `NEW-teilfreigabe`. (2026-12-21)
- References: `NEW-figuren-als-akteure`, `NEW-teilfreigabe`; Befund Lauf `0973acad` (2026-12-21)

## 2026-12-21 – Befund aus den Logs des Owners (Lauf `0973acad`, Eingabe `904cac9c`)

Ein Spieldurchlauf eines Laufs, der mit „Weltextraktion = aus“ angelegt wurde. Die Startwelt enthält deshalb nur die Spielfigur (Seed-Welt, `projection_chars` 57, 1 Entität). Danach wurde mit Weltextraktion = an gespielt. Jeder Zug muss daher Ort, Figuren und Gegenstände neu anlegen.

| Versuch | Extraktion | Vorschlag | Ergebnis |
|---|---|---|---|
| 1 (07:35) | 211 s, Denken 3524 | 10 Einträge, 4 neue Entitäten | abgelehnt: `possesses_source_not_actor` (neue Figur besitzt neuen Gegenstand), 9 Einträge verworfen |
| 2 (07:40) | abgebrochen | – | Backend um 07:45 neu gestartet, Anfrage verloren |
| 3 (07:47) | 155 s, Denken 2595 | 11 Einträge, 3 neue Entitäten | abgelehnt: `possesses_source_not_actor`, 10 Einträge verworfen |

- Die Vorschläge sind inhaltlich plausibel: neuer Händler, Ort, Ware, Händler besitzt Ware, alle Belege in der Erzählung. Allein die fehlende Akteursrolle der neuen Figur verwirft den ganzen Zug.
- In Versuch 3 stehen zusätzlich zwei Figuren unter `scene` (Spielfigur und neue Figur, `scene_kind` character). Ohne die Besitz-Ablehnung wäre das vermutlich der nächste Ablehnungsgrund (`scene_not_location`). Prüfen, ob der Extraktions-Prompt „Szene = Ort“ klar genug sagt.
- Alles-oder-nichts: Ein ungültiger Eintrag verwirft alle übrigen. Mögliche Folgearbeit, braucht eine Architekturentscheidung: nur den Eintrag verwerfen.

State confirmed after entry 2026-12-21 — Aufteilung nach Rückfrage (da7fe284ca6a)

## 2026-12-21 — Aufteilung nach Rückfrage

### Discussed

- Welche neuen Typen sollen eine Akteursrolle bekommen? Optionen: nur Figuren (wie heute beim Spielstart, einheitlich) oder auch Kreaturen und Fraktionen (dann den Spielstart mit anpassen).
- Soll ein ungültiger Eintrag weiter den ganzen Zug verwerfen?

### Decided

- Owner: für jetzt nur Figuren. Kreaturen und Fraktionen sollen nicht vergessen werden. Deshalb gehen Figuren in den neuen Task `NEW-figuren-als-akteure`, und dieser Task bleibt für Kreaturen und Fraktionen offen.
- Owner: Die Szenen-Regel (Szene = Ort) kommt mit in `NEW-figuren-als-akteure`.
- Owner: Gescheiterte Einträge sollen nicht mehr den ganzen Zug verwerfen, sondern ins Log, damit nachvollziehbar ist, was schiefging. Dafür gibt es den neuen Task `NEW-teilfreigabe`.

### Open

- Rolle für Kreaturen und Fraktionen (neutral?).
