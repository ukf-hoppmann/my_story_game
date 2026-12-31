# TASK-134 — Testspiel mit Hauptquest

## State

- Goal/Status: Zwei Spiele mit Hauptquest ausgewertet. Im zweiten (10 Züge, Gemini) passte die Quest, endete aber zu früh: Beide Etappen wurden gezählt, ohne erreicht zu sein. Kriterium 1 ist damit nicht erfüllt. (2026-12-31)
- Next step: Owner entscheidet über die Nacharbeit; danach ein neues Spiel. (2026-12-31)
- Open:
  - Gegen zu frühes Zählen: Weg A bis D, Empfehlung A und B, siehe letzter Eintrag (2026-12-31)
- Decided:
  - Etappen mit Anzahl umsetzen, Aufgabe `TASK-135` (Owner, 2026-12-27)
- References: STORY-026, STORY-026_spec.md; TASK-104 (Gegenstände aus demselben Spiel), TASK-135

State confirmed after entry 2026-12-31 — Zweites Testspiel: beide Etappen zu früh gezählt (771e0190d424)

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

- Der Owner gibt Weg C samt den Ergänzungen frei. Alles Weitere steht in `TASK-135`.

### Decided

- Etappen mit Anzahl umsetzen (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-31 — Zweites Testspiel: beide Etappen zu früh gezählt

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`. Der Owner meldet, dass die Quest zu früh abgeschlossen wurde. Das stimmt.

| Etappe | Gezählt in | Beleg des Modells sinngemäß | Urteil |
|---|---|---|---|
| Kühlung | Zug 3 | Temperatur bleibt auf dem jetzigen Stand | falsch: nicht heruntergekühlt, nur nicht weiter gestiegen |
| Lebenserhaltung | Zug 10 | Messwert ist gefallen und hält sich | falsch: Die Ventile sind blockiert, nur eine Abdeckung ist offen |

- Mit der zweiten Etappe waren alle voll, und das Spiel schloss die Quest nach Zug 10 ab. Das Zählen arbeitet richtig, falsch ist die Antwort des Modells. Die Freigabe prüft nur, ob ein Beleg da ist, nicht ob er zur Etappe passt.
- Beide Belege stehen wörtlich in der Erzählung, und beide sagen „stabilisiert“. Vermutlich zieht das Wort an, weil die Beschreibung der Quest verlangt, dass alles wieder „stabil“ arbeitet. Der Prompt verlangt den Wortlaut der Etappe und im Zweifel eine leere Liste; daran hielt sich das Modell nicht.
- In der Welt stand nach Zug 10 weiter der Fakt, dass die Lebenserhaltung ausgefallen ist. Die Prüfung bekommt die Welt nach `llm-integration` §6d nicht zu sehen.
- In den übrigen 8 Zügen war die Prüfung richtig leer.
- Die Quest passte zur Geschichte. Auch die danach vorgeschlagene passt; sie beschreibt im Kern den Rest der alten.

Wege:

| Weg | Für | Gegen |
|---|---|---|
| A: Prompt schärfen: Ein Wert, der sich nur hält, und eine Zwischenmeldung sind kein Abschluss | klein, keine Regeländerung | der heutige Prompt ist schon streng |
| B: Das Modell nennt je Eintrag zuerst, was für die Etappe noch fehlt; gezählt wird nur, wenn nichts fehlt | das Modell muss den Widerspruch aussprechen, das Spiel kann danach entscheiden | Schema und Freigabe ändern sich, dazu ein Satz in `story-turn` Regel 4 |
| C: Die Prüfung sieht auch die aktuellen Fakten | fängt Widersprüche zur Welt ab | Regeländerung in §6d; veraltete Fakten könnten richtige Abschlüsse verhindern |
| D: anderes, größeres Modell nur für die Prüfung | kein Umbau am Prompt | sie nutzt fest das Extraktionsmodell; Wirkung nicht gemessen |

Empfehlung: A und B zusammen. In beiden Fällen reichte die Erzählung des Zugs, um den Fehler zu sehen. C erst, wenn das nicht genügt.

### Decided

- Noch nichts.

### Open

- Weg wählen und eine Aufgabe unter `STORY-026` anlegen.
