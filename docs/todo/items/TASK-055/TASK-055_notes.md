# TASK-055 — Spezialisierte WorldState-Extraktion (mehrere fokussierte Aufrufe) prüfen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. Drei Aufrufe bleiben Standard. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open:
  - Bekannte Lücken ohne eigenen Task: Vergleich mit der gemeinsamen Extraktion und Dauer mit paralleler Zusammenfassung nicht gemessen; die Fehlermeldung an den Spieler nennt den gescheiterten Teil nicht (2026-12-26)
- Decided:
  - Abschluss bestätigt; drei Aufrufe bleiben Standard (Owner, 2026-12-26)
  - Aufteilung nach Fragen: Entitäten, Beziehungen und Szene, Fakten. (2026-12-21)
  - Anzahl flexibel, Standard 3. (2026-12-21)
  - Regeländerungen `prompt-profile` 4 und `llm-integration` §6 freigegeben. (2026-12-21)
  - Je gescheitertem Teil genau eine Wiederholung. (2026-12-21)
  - Zusammenfassung parallel zur Extraktion; was gleichzeitig läuft, stellt der Admin im Tab „Spiel“ ein. (2026-12-26)
  - Gleichzeitige Modellaufrufe: Standard 4 statt 3 (Owner, 2026-12-27)
- References: Spec TASK-055_spec.md; TASK-083, STORY-020, STORY-024

State confirmed after entry 2026-12-27 — Standard für gleichzeitige Aufrufe (052ff427d36f)

## 2026-12-21 — Aufteilung und Messung

### Discussed

- Aufteilen in 2 Stufen (erst Entitäten, dann Rest): Verweise sicher, aber nur 2 Aufrufe gleichzeitig. Verworfen zugunsten von 3 gleichzeitigen Aufrufen mit Namensauflösung; Nachteil: Ein abweichend benannter Eintrag wird verworfen.
- Aufteilen nach Entitätsart (Figuren, Gegenstände, Orte): verworfen, weil Beziehungen die Arten verbinden.
- Beliebiges N: Mehr als 3 würde Zusammengehöriges trennen. 1 bis 3 als Gruppen der drei Teile.
- Messung des Owners (`tools/llm_parallel_bench.py`, `gemma-4-e4b`, 1800 Token Eingabe): `load` 2,31-fach bei 3, 1,78-fach bei 4; `split` 1,63-fach bei 3. Eingaben werden offenbar nacheinander gelesen (rund 2 s je Aufruf). Zweiter Durchgang unvollständig.

### Decided

- Der Owner will die Aufteilung auf N mit Standard 3 und hat die Spec beauftragt.

### Open

- Regeländerungen, Wiederholung je Teil, Messung mit dem Extraktionsmodell.

## 2026-12-21 — Freigabe der Regeln und der Wiederholung

### Decided

- Der Owner hat beide Regeländerungen und die eine Wiederholung je Teil freigegeben. Offen from 2026-12-21 (Regeländerungen, Wiederholung je Teil) resolved.

### Open

- Umsetzung noch nicht freigegeben; Messung mit dem Extraktionsmodell.

## 2026-12-21 — Umsetzung

### Discussed

- Umgesetzt nach Spec: `PART_GROUPS`, `MergeExtractionParts`, Teil-Schemata, `[extraction] parts`, Variante V4 im Vergleichs-Tool.
- Abweichung von der Spec: Den gescheiterten Teil nennen nur die Logzeilen, nicht die Fehlermeldung des Zugs.
- Tests: Backend 1546 bestanden, 115 übersprungen (PostgreSQL ohne DSN), Tools 176 bestanden. Der bekannte wacklige Test `test_a_rejected_local_reference_logs_area_and_shape_only` schlug in einem Lauf fehl.

### Open

- Messung und Spieltest mit echtem Modell durch den Owner.

## 2026-12-25 — In `main`, erstes ganzes Spiel

### Discussed

- Der Owner hat ein Spiel mit 10 Zügen und `gemma-4-e4b` mit 3 parallelen Aufrufen gespielt. In den geloggten Zügen liefen alle 21 Teilaufrufe ohne Denken durch; der Entitäten-Aufruf bestimmt mit 31 bis 55 s die Dauer (`TASK-083`, 2026-12-24).
- Die dabei gefundenen Dubletten kommen nicht aus der Aufteilung: Weltausschnitt und Freigabe sind dieselben wie bei der gemeinsamen Extraktion. Behoben werden sie in `STORY-024`.

### Decided

- Der Branch ist nach `main` gemergt und Basis für `STORY-024` (Owner, 2026-12-25).

### Open

- Qualität und Dauer im Vergleich zur gemeinsamen Extraktion sind weiter nicht gemessen.

## 2026-12-26 — Zusammenfassung parallel, Ablauf einstellbar

### Discussed

- Frage des Owners: Kann die Zusammenfassung parallel zur Extraktion laufen? Ja, sie braucht nur die Züge ihres Fensters und die Konfiguration, nichts aus Extraktion oder Freigabe.
- Nachteil: Scheitert die Extraktion, kann ein Zusammenfassungs-Aufruf umsonst gelaufen sein.
- Zwei Einstellungen statt fester Abläufe: Obergrenze gleichzeitiger Aufrufe (1 bis 4) und Zusammenfassung parallel oder danach. Damit gehen alle vom Owner genannten Fälle (nur zwei zugleich, alles nacheinander, erst Extraktion parallel und dann Zusammenfassung).
- Standard 3 statt 4, weil in der Messung vom 2026-12-21 vier Aufrufe langsamer waren als drei. Die Zusammenfassung wartet dann auf den ersten freien Platz.
- `[extraction] parts` bleibt in `app.toml`: Es legt fest, wie die Extraktion geteilt wird, nicht wie viel zugleich läuft.
- Geprüft mit nachgestelltem Modell (Wartezeiten, echter HTTP-Client, PostgreSQL): alle fünf Kombinationen laufen wie eingestellt.

### Decided

- Zusammenfassung parallel, dazu die Einstellung im Tab „Spiel“ (Owner, 2026-12-26).
- Nach `main` gemergt (Owner, 2026-12-26).

### Open

- Messung mit echtem Modell. `TASK-117` (Zeitpunkt der Zusammenfassung als Policy) ändert dieselbe Stelle in `PlayStoryTurn` und ist weiter offen.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Open from 2026-12-21 (ob 3 der Standard bleibt) resolved: ja. Im ersten Testspiel lief in den geloggten Zügen jeder Teilaufruf durch; ein Umstieg zurück ist jederzeit über `[extraction] parts` möglich.

### Decided

- Drei Aufrufe bleiben Standard; der Task wird abgeschlossen, ohne V0 gegen V4 zu messen (Owner).

### Open

- Siehe Kopf.

## 2026-12-27 — Standard für gleichzeitige Aufrufe

### Discussed

- Der Owner stellt nach jedem Zurücksetzen von Hand auf 4 um. Die Messung vom 2026-12-21 sprach für 3; wer es braucht, stellt es im Tab „Spiel“ um.
- Die Aufteilung der Extraktion in drei Teile (`[extraction] parts`) ändert sich nicht.

### Decided

- Der Standard ist 4 (Owner).

### Open

- Nichts.
