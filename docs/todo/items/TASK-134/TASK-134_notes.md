# TASK-134 — Testspiel mit Hauptquest

## State

- Goal/Status: Erstes Spiel mit Hauptquest (7 Züge) liegt als Export vor. Fund: Eine Quest, die mehrere kleine Aufträge verlangt, galt nach dem ersten angenommenen als erledigt. (2026-12-27)
- Next step: Neues Spiel mit leerer Datenbank spielen und bewerten; `NEW-quest-etappen` ist in `main` (Backend 0.12.0, Frontend 0.10.0). (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Etappen mit Anzahl umsetzen, Aufgabe `NEW-quest-etappen` (Owner, 2026-12-27)
- References: STORY-026, STORY-026_spec.md; TASK-104 (Gegenstände aus demselben Spiel)

State confirmed after entry 2026-12-27 — Etappen freigegeben (2438325b8537)

## 2026-12-27 — Quest zu früh erledigt

### Discussed

Anlass: Der Owner meldet, dass schon der erste Auftrag die Quest erfüllt hat, obwohl sie mehrere kleine vor einem großen verlangt. Es soll gezählt werden, und zwar bei Quests allgemein.

Befund (Export vom 2026-12-27, Modell Gemma 4 E4B):

- In allen 7 Zügen urteilte die Prüfung „offen“. Beendet hat die Quest „Noch mal prüfen“ nach Zug 7: Es bekommt alle Züge seit Beginn und nahm die Zusage der Figur als Beleg. Der Auftrag war angenommen, nicht erledigt.
- Die Beschreibung der Quest widerspricht sich: Ein Satz verlangt einen Auftrag, der nächste mehrere.
- Es gibt keinen Ort für einen Zwischenstand. `Goal` kennt nur offen oder beendet, die Prüfung nur `open`, `completed`, `failed`. Im Zug sieht sie nur die neue Erzählung und kann deshalb nie wissen, der wievielte Auftrag es ist.

Kernfrage: Wie hält eine Quest fest, was schon geschafft ist?

| Weg | Für | Gegen |
|---|---|---|
| A: nur den Prompt schärfen | klein | Im Zug fehlt der Zwischenstand weiterhin, das Modell müsste raten |
| B: eine Zahl je Quest | einfach | „Erst mehrere kleine, dann der große“ passt nicht hinein |
| C: 1 bis 3 Etappen, jede mit Anzahl (empfohlen) | deckt einfache, zählende und zusammengesetzte Quests ab | Migration, API, Oberfläche und Regeländerung |

Vorschlag zu C:

- Jede Quest hat 1 bis 3 Etappen mit Text und fester Anzahl (1 bis 5). Eine einfache Quest hat eine Etappe mit Anzahl 1 und verhält sich wie heute. „Mehrere“ wird beim Anlegen zu einer Zahl. Der Wizard zeigt die Etappen und lässt sie ändern.
- Das Modell meldet nur, dass die Erzählung etwas abschließt: Etappe, Kurzname, Belegstelle. Zählen und Beenden macht das Spiel. Erledigt ist die Quest, wenn alle Etappen voll sind; `completed` vom Modell entfällt, `failed` bleibt.
- Die Prüfung sieht, was schon gezählt ist, damit derselbe Auftrag bei Annahme, Abschluss und Lohn nicht dreimal zählt. Angenommenes zählt nicht. Je Zug höchstens ein Eintrag je Etappe. Die Reihenfolge der Etappen ist frei.
- „Noch mal prüfen“ trägt Fehlendes nach und beendet die Quest nur, wenn dann alles voll ist.
- Der Erzähl-Prompt bekommt den Stand, der Text nennt keine Zahlen.
- Oberfläche: „1 von 3“ mit Kurzname und Zug; ein falsch gezählter Eintrag lässt sich entfernen.
- Die Etappen gehören zu `Goal`, Nebenquests bekommen sie später ohne Zusatz.
- Betroffen: `llm-integration` §6d, `story-turn` Regel 4 („Goals“), Spec von `STORY-026` (Fortschritt war dort ausgeschlossen).
- Reihenfolge: nach „Gegenstände mit festem Verbleib“ (`STORY-024`), beide ändern Freigabe und Prompts.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-27 — Etappen bei einfachen Quests

### Discussed

- Frage des Owners: Passen Etappen auch zu „Finde den Schatz“ und zu Quests, die heute niemand vorhersieht? Seine Idee: Das wäre einfach 0 von 1.
- Antwort: Ja. Eine Etappe mit Anzahl 1 ist der Normalfall und fängt alles auf, was sich nicht zählen lässt.
- Ergänzung zum Vorschlag: Mehr als 1 von 1 gibt es nur, wenn die Quest selbst mehrere Dinge verlangt. Zwischenschritte auf dem Weg (Karte finden, Insel erreichen) sind keine Etappen; sie würden den Weg vorschreiben. Bei 1 von 1 zeigt die Oberfläche keine Zahl.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-27 — Etappen freigegeben

### Discussed

- Der Owner gibt Weg C samt den Ergänzungen frei. Alles Weitere steht in `NEW-quest-etappen`.

### Decided

- Etappen mit Anzahl umsetzen (Owner, 2026-12-27).

### Open

- Siehe Kopf.
