# TASK-081 – Notizen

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
