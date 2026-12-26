# TASK-117 — Zeitpunkt der Zusammenfassung als eigene Policy

## State

- Goal/Status: Umgesetzt und geprüft, mit `main` zusammengeführt, wartet auf Bestätigung durch den Owner. (2026-12-26)
- Next step: Owner prüft; in bestehenden Datenbanken den neuen Zusammenfassungs-Prompt übernehmen. (2026-12-26)
- Open:
  - Fensterregel: Bleibt nach einem Fenster von 20 Zügen ein Rest unter N, folgt er erst, wenn wieder N Züge offen sind, nicht schon beim nächsten Zug. (2026-12-26)
  - `app.toml` erlaubt weiter ein `interval` über 20; die Oberfläche nur 1 bis 20. (2026-12-26)
  - „Auf Original zurücksetzen“ ist bei nie bearbeiteten Einträgen ausgegraut, auch wenn das Original neuer ist; nicht Teil des Tasks. (2026-12-26)
  - Einstellungen bei 420 px: Die Reiterleiste macht die Seite 739 px breit, auf allen Reitern; nicht Teil des Tasks. (2026-12-26)
- Decided:
  - Zusammenfassung als Prosa (Owner, 2026-12-26)
  - Einstellung „alle N Züge“ unter „Spiel“, neue Fensterregel, die den Fehler behebt (Owner, 2026-12-26)
  - Das Intervall wird in den Einstellungen unter „Spiel“ änderbar; Tendenz zur reinen Anzahl der Züge (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-117_spec.md; `application/story_summary/`; `docs/development/architecture.md` Regel 4, `story-turn` Regel 5

State confirmed after entry 2026-12-26 — Merge mit `main` (a925d7de3c38)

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

## 2026-12-26 — Stichpunkte statt Prosa

### Discussed

- Der Owner hatte sich die Zusammenfassung als Prosa vorgestellt; seit Kurzem erscheint sie als Stichpunkte mit Markdown (Bild aus der Chronik).
- Ursache: der aktive Prompt-Satz. Die Überschriften im Bild („Konkrete Absprachen, Ziele und relevante offene Fragen“) und die Kennzeichnung von Tatsache und Vermutung stehen so nur in `sets/gemini_combined.toml`.

| Prompt-Satz | verlangt |
|---|---|
| Standard (`1.toml`), `chatgpt` | Prosa ohne Aufzählungen und Überschriften |
| `chatgpt_gemini` | knappe Prosa ohne Überschriften |
| `gemini`, `gemini_chatgpt`, `gemini_combined` | Stichpunkte |

- Der Text im Standard ist seit August unverändert; die Sätze gibt es seit dem 20.12. Die Chronik zeigt den Text ohne Markdown-Auswertung, deshalb sind die Sternchen sichtbar.
- Zweiter Befund: Alle sechs Texte verlangen, eine „bisherige Zusammenfassung“ fortzuschreiben und zu ersetzen. Seit den angehängten Absätzen (`TASK-032`) bekommt das Modell gar keine bisherige Zusammenfassung mehr. Bei einem Intervall über 1 passt auch „den neuen Zug“ nicht.
- Lösung: ein gemeinsamer Text für Standard und alle Sätze, in der Spec.
- Bestehende Datenbanken behalten ihre Texte: Ein geänderter Text gilt erst nach „Auf Original zurücksetzen“ dieser Aufgabe oder mit leerer Datenbank.
- Ob das kleine Vorgabemodell (Gemma 4 E4B) die Vorgabe einhält, ist nicht geprüft; hier gibt es kein Modell. Prüfen im zweiten Testspiel (`TASK-104`).
- Beobachtet, nicht Teil des Tasks: Das Modell kennt den Namen der Spielfigur bei der Zusammenfassung nicht („Spieler (unbenannt)“), weil es nur Eingabe und Erzählung bekommt.

### Decided

- Umfang aus dem vorigen Eintrag bestätigt („Ansonsten passt das“); dazu Prosa (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Neuer Stand von `main`

### Discussed

- Migration 022 ist vergeben; die Einstellung bekommt 023.
- Ein Zug kann jetzt ohne Eingabe sein; im Abschnitt [turns] fehlt dann die Zeile „Spieler: …“. Der neue Prompt-Text passt dazu.
- Der Fehler nach einer gescheiterten Zusammenfassung ist auf 0.8.0 erneut nachgestellt.

### Decided

- Nichts Neues entschieden.

### Open

- Nichts.

## 2026-12-26 — Umsetzung

### Discussed

- Der Fehler war vor dem Umbau mit Tests nachgestellt (nach gescheiterter Zusammenfassung und nach Intervallwechsel); bei festem Intervall ohne Fehler entstehen dieselben Absätze wie vorher.
- Die Policy liegt in `application/story_summary/`, die Einstellung in `story_summary_setting` (Migration 023).
- Prompts in bestehenden Datenbanken: Beim Start werden nur fehlende Einträge ergänzt, gespeicherte Texte nie überschrieben. Nachgestellt: Der alte Text bleibt. „Auf Original zurücksetzen“ am Eintrag ist erst nach einer eigenen Bearbeitung aktiv (etwas ändern, speichern, zurücksetzen); sonst „Alle Aufgaben zurücksetzen“, das auch andere bearbeitete Aufgaben zurücksetzt. Beides wirkt nur auf den aktiven Prompt-Satz. Daran wurde nichts geändert.
- Hinweistext: Aus dem Kontextaufbau (letzte zwei Züge im Wortlaut, letzte zwei Absätze) folgt, dass ab Intervall 4 zeitweise Züge weder wörtlich noch zusammengefasst beim Modell ankommen. Der Text sagt das.
- Browser geprüft (1280 und 420 px, ungültige Werte, ohne Admin-Rolle), mit echtem Backend und ersetzter Anmeldung, ohne Keycloak und ohne Modell.

### Decided

- Nichts Neues entschieden.

### Open

- Siehe Kopf.

## 2026-12-26 — Merge mit `main`

### Discussed

- Die Migration heißt jetzt `024_story_summary_setting.sql`; 023 gehört auf `main` dem Ablauf eines Zuges. Eine Datenbank mit angewandter 023 bekommt 024 und lässt sich danach einstellen (geprüft mit PostgreSQL 16).
- `PlayStoryTurn` fragt die `SummaryPolicy` einmal je Zug nach der Erzählung, vor dem `TurnCallPool`. Ob der Aufruf neben der Extraktion oder danach läuft, entscheidet der Ablauf aus `TASK-055`; `summary_interval` gibt es in `PlayStoryTurn` nicht mehr.
- Neue Tests in `test_summary_sequence.py`: gescheiterte Zusammenfassung parallel zur Extraktion mit Nachholen im nächsten Zug, und Fenster über mehrere Züge parallel zur Extraktion.
- Der Hinweistext der Einstellung gilt auch mit parallelem Ablauf und blieb unverändert.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.
