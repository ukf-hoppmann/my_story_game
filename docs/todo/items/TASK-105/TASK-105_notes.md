# TASK-105 — Fester Steckbrief: eigene Felder für Figuren

## State

- Goal/Status: Noch nicht geplant. Das erste Testspiel zeigt, dass der Steckbrief gebraucht wird. (2026-12-25)
- Next step: Owner entscheidet, ob `TASK-105` und `TASK-106` jetzt geplant werden. (2026-12-25)
- Open:
  - Jetzt planen und erst nach dem zweiten Testspiel nach `main`? Empfehlung: ja (2026-12-25)
  - Welche Felder? Vorschlag: Alter, Geschlecht, Aussehen, Rolle oder Beruf, Herkunft; alle freiwillig, in Worten (2026-12-25)
  - Darf ein Zug ein leeres Feld einmalig füllen? Empfehlung: ja, danach fest (2026-12-25)
- Decided:
  - Noch nichts in diesem Task; frühere Entscheidungen stehen in `TASK-079` (2026-12-25)
- References: STORY-024, TASK-079 (Vorarbeit), TASK-101, TASK-104, TASK-106, TASK-107

State confirmed after entry 2026-12-25 — Ist der Steckbrief schon jetzt sinnvoll? (46b6c66afcee)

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
