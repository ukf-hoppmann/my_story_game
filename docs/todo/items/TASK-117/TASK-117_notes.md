# TASK-117 — Zeitpunkt der Zusammenfassung als eigene Policy

## State

- Goal/Status: Vorgehen fast bestätigt; dazu kommen eine Einstellung in der UI und die Behebung eines gefundenen Fehlers. (2026-12-26)
- Next step: Owner bestätigt den erweiterten Umfang; danach Goal und Kriterien anpassen. (2026-12-26)
- Open:
  - Erweiterter Umfang: neue Fensterregel, die den Fehler behebt, und Einstellung „alle N Züge“ (2026-12-26)
- Decided:
  - Das Intervall wird in den Einstellungen unter „Spiel“ änderbar; Tendenz zur reinen Anzahl der Züge (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regel 4, `story-turn` Regel 5; `application/world_tracking/` (Vorbild)

State confirmed after entry 2026-12-26 — Einstellung in der UI, Fehler nach gescheiterter Zusammenfassung (ea61b3b2b4b5)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `play_story_turn.py:236` entscheidet mit `next_sequence % self._summary_interval == 0` selbst, ob zusammengefasst wird, und schneidet das Fenster der Züge gleich mit aus (Zeilen 236 bis 245).
- Regel 4 trennt: Die Policy entscheidet, wann etwas passiert, der Workflow bestimmt die Reihenfolge. Beim Welt-Tracking ist das im selben Ablauf schon so gelöst (`WorldTrackingPolicy`).
- Kleiner Umbau ohne neues Verhalten.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen

### Discussed

- Eine Policy bekommt die Zugnummer und die bisherigen Züge und antwortet entweder „nicht fällig“ oder mit den Zügen, die zusammengefasst werden. `PlayStoryTurn` führt nur noch aus.
- Die erste Fassung macht genau das von heute: alle N Züge. N steht in `Backend/configs/app.toml` (`[story_summary] interval`) und ist dort derzeit 1, also nach jedem Zug.
- Andere Regeln, etwa nach Textlänge oder bei Szenenwechsel, wären danach ein neuer Baustein ohne Änderung am Zug-Ablauf. Sie sind nicht Teil des Tasks.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Einstellung in der UI, Fehler nach gescheiterter Zusammenfassung

### Discussed

- Wunsch des Owners: Intervall in den Einstellungen anpassen. Seine Tendenz: nur die Anzahl der Züge, keine andere Regel. Empfehlung: ebenso; die Policy lässt andere Regeln später zu.

**Gefundener Fehler, heute schon wirksam.** Nachgestellt mit den Testattrappen aus `test_play_story_turn.py`, ohne Modell und ohne Datenbank:

| Fall | Ergebnis |
|---|---|
| Intervall 1, alle Zusammenfassungen gelingen | alle Züge ok |
| Intervall 1, eine Zusammenfassung scheitert | dieser Zug ok, der nächste wird abgelehnt: „Zusammenfassungs-Absätze müssen lückenlos aneinander anschließen“ |
| Intervall 2, eine Zusammenfassung scheitert | der nächste fällige Zug wird abgelehnt |
| Intervall im laufenden Spiel von 1 auf 2 geändert | der nächste fällige Zug wird abgelehnt |

- Ursache: `PlayStoryTurn` berechnet das Fenster aus Zugnummer und Intervall. `StoryState` verlangt aber, dass jeder Absatz genau an den letzten anschließt. Fehlt einer oder ändert sich das Intervall, passt das nicht mehr.
- Folge: Auch jeder neue Versuch wird abgelehnt, solange die Zusammenfassung gelingt. Das Spiel hängt fest. Verletzt `story-turn` Regel 5 dem Sinn nach (eine gescheiterte Zusammenfassung darf Züge nicht verhindern). Ob das in echten Spielen schon vorkam, ist nicht untersucht.
- Neue Fensterregel: Fällig ist es, wenn seit dem letzten Absatz mindestens N Züge vergangen sind; zusammengefasst wird alles seit dem letzten Absatz, höchstens 20 Züge auf einmal, der Rest beim nächsten Zug. Damit holt der nächste Zug Fehlendes nach, festhängende Spiele laufen weiter, und das Intervall ist jederzeit änderbar. Bei festem Intervall ohne Fehler kommt dasselbe heraus wie heute.

**Einstellung:** Feld „Zusammenfassung alle … Züge“ (1 bis 20) unter Einstellungen, Spiel; gilt für alle Spiele ab dem nächsten Zug, gebaut wie Welt-Tracking. Vorgabe bleibt `app.toml`, bis etwas gespeichert ist.

**Zur Wahl der Zahl** (gemessen mit 13 Zügen): Das Modell bekommt die letzten zwei Züge im Wortlaut und die letzten zwei Absätze (`context_segment_count = 2`).

| Intervall | im Wortlaut | aus Absätzen |
|---|---|---|
| 1 (heute) | Zug 12 und 13 | Zug 12 und 13, also nichts Älteres |
| 2 | Zug 12 und 13 | Zug 9 bis 12 |
| 4 | Zug 12 und 13 | Zug 5 bis 12 |

- Mit Intervall 1 trägt die Zusammenfassung also nichts über die letzten zwei Züge hinaus bei. `context_segment_count` bleibt in `app.toml`.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.
