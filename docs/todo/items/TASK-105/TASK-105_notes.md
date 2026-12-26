# TASK-105 — Fester Steckbrief: eigene Felder für Figuren

## State

- Goal/Status: Umgesetzt auf dem Arbeitsbranch, wartet auf Bestätigung. (2026-12-25)
- Next step: Nach dem zweiten Testspiel nach `main`, mit neuer Freigabe. (2026-12-25)
- Open:
  - Altersvorgabe für alle Genres: nicht Teil der Freigabe, bleibt in `TASK-080` offen (2026-12-25)
- Decided:
  - Plan, Regeltexte und angepasste Kriterien freigegeben; ohne Altersvorgabe (Owner, 2026-12-25)
  - Felder: Alter, Geschlecht, Aussehen, Rolle und Herkunft, Charakterzüge, Fähigkeiten; alle freiwillig, auch das Alter (Owner, 2026-12-25)
  - `TASK-105` und `TASK-106` jetzt planen (Owner, 2026-12-25)
- References: Spec TASK-105_spec.md; STORY-024, TASK-079 (Vorarbeit), TASK-080, TASK-101, TASK-104, TASK-106, TASK-107

State confirmed after entry 2026-12-25 — Umsetzung (8bdead57d9a8)

## 2026-12-25 — Ist der Steckbrief schon jetzt sinnvoll?

### Discussed

- Kernfrage des Owners: `TASK-105` bis `TASK-107` erst angehen, wenn der Rest stimmt, oder schon jetzt?
- Befund aus dem ersten Testspiel (`TASK-104`):
  - Alle drei Figuren haben als Beschreibung nur eine Momentaufnahme vom Spielstart (wo jemand steht, was jemand gerade hält). Alter, Geschlecht und Aussehen fehlen, Fakten gibt es zu keiner. Der Prompt verlangt „wer oder was es ist, nicht was es gerade tut“; das Modell hielt sich nicht daran.
  - Seit `TASK-101` ändert kein Zug die Beschreibung. Die Momentaufnahme bleibt also das ganze Spiel stehen.
  - Ein in der Erzählung genanntes Augenmerkmal wurde als Zustand gespeichert und zwei Züge später wieder beendet. Für feste Merkmale gibt es keinen Platz.

| Weg | Für | Gegen |
|---|---|---|
| `TASK-105`/`TASK-106` jetzt planen, auf dem Branch umsetzen, erst nach dem zweiten Testspiel nach `main` (Empfehlung) | keine Wartezeit; das Testspiel misst nur die vier letzten Verbesserungen | der Plan kann sich durch das Testspiel noch ändern |
| Alles erst nach dem Testspiel | feste Reihenfolge wie beschlossen | die Entscheidungen zu den Feldern hängen nicht vom Testspiel ab |
| Auch `TASK-107` jetzt | alles in einem | braucht den Steckbrief und längere Spiele mit genug Taten |

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-25 — Felder und Verhalten

### Discussed

- Der Owner wählt den Kern und zusätzlich Fähigkeiten. Alles ist freiwillig, vorbereitet und kann auch im Lauf des Spiels gesetzt werden. Sprechweise ist nicht dabei.
- Die Empfehlung, das Alter zur Pflicht zu machen, ist damit verworfen. Folge: Bei leerem Alter weiß das Modell nicht, ob jemand erwachsen ist. Die Altersvorgabe in `TASK-080` fängt das ab, sobald sie gilt.
- Zurückspulen: Es stellt die alte Welt wieder her und würde eine Korrektur des Nutzers verlieren, gerade beim häufigen Neu-Erzählen des letzten Zugs. Vorschlag: vom Nutzer Bearbeitetes bleibt, von Zügen Ausgefülltes wird zurückgenommen.
- Beschreibung: Bei Figuren schreibt sie nur noch der Nutzer. Verworfen: sie ganz durch den Steckbrief zu ersetzen, weil der freie Text im Startdialog dann keinen Platz hätte.

### Decided

- Felder wie oben, alle freiwillig (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Der Owner gibt den Plan zur Umsetzung frei. Die angebotene Erweiterung um die Altersvorgabe wählt er nicht; sie bleibt in `TASK-080`.

### Decided

- Umsetzung auf dem Arbeitsbranch, mit Regeltexten und angepassten Kriterien (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec, auf dem Arbeitsbranch (3a648a9, f05e5b9, cd44954). Alle Kriterien sind erfüllt und getestet.
- Festlegungen dabei:
  - Das Formular in der Welt-Ansicht merkt sich nur angefasste Felder. Sonst würde Speichern ein Feld leeren, das ein Zug inzwischen gefüllt hat.
  - Füllt ein Zug nach einer Bearbeitung durch den Nutzer ein weiteres Feld dieser Figur, bleibt auch das beim Zurückspulen stehen: Die Regel gilt für die ganze Figur, nicht je Feld.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.
