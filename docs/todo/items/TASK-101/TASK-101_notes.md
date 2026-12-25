# TASK-101 — Grundbeschreibung schützen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.7). (2026-12-25)
- Next step: Testspiel `TASK-104` mit leerer Datenbank, dort die Messung nachher; danach Bestätigung durch den Owner. (2026-12-25)
- Open:
  - Kriterium 4 (Messung nachher) braucht das Testspiel `TASK-104` (2026-12-25)
- Decided:
  - Momentane Zustände werden nicht gespeichert, auch nicht am Spielstart (Owner, 2026-12-25)
  - Zustände werden einzeln ergänzt und beendet (Owner, 2026-12-25)
  - Umsetzung in neuer Session mit Sonnet (Owner, 2026-12-25)
- References: Spec TASK-101_spec.md; STORY-024, TASK-102, TASK-083, TASK-095, TASK-079, TASK-105

State confirmed after entry 2026-12-25 — Zwei Umsetzungen verglichen (dcbf72d497c5)

## 2026-12-25 — Planung mit den geloggten Antworten

### Discussed

**Kernfrage: Reicht es, die Beschreibung aus den Updates zu nehmen?**

- Nein. Die Zustände haben dasselbe Problem. Schon am Spielstart hatten alle drei Figuren nur momentane Zustände, eine Umarmung stand vom ersten geloggten Zug bis zum Ende des Spiels.
- 34 Updates in 7 Antworten, alle mit neuer Beschreibung; nur 13 änderten überhaupt einen Zustand. Der Rest wiederholte Vorhandenes.
- 9 Zustände verschwanden, weil das Modell sie nicht noch einmal nannte. Hier war das harmlos, eine Verletzung ginge genauso verloren.
- Der Prompt verlangt schon länger nur Anhaltendes, das Modell hält sich nicht daran. Bei Fakten löst `TASK-095` das mit einer Einordnung im Antwortformat.
- Antwortlänge des Entitäten-Aufrufs (Zeichen, Median): Updates 87 %, davon Beschreibungen 17 % und Zustandstexte 23 % der ganzen Antwort. Der Aufruf ist mit 44 s im Median der längste der drei parallelen; Fakten 28 s, Beziehungen 26 s. Wird er kurz, spart der Zug höchstens etwa 16 s, weil danach die anderen beiden bestimmen.

**Optionen für Momentanes**

- A: wie im bisherigen Ziel in die Zustände schreiben. Wenig Umbau, aber es bleibt liegen und lädt das Modell zum Wiederholen ein.
- B: im Antwortformat einordnen lassen und nicht speichern. Gleiches Muster wie bei Fakten; der Erzähler kennt das Momentane aus den letzten Zügen. Risiko: falsch eingeordnete Verletzung. Empfohlen.
- C: nur den Prompt schärfen. Hat bisher nicht gewirkt.

**Risiko eingefrorene Beschreibung**

- Am Spielstart beschrieb das Modell zwei Figuren nur über ihre Haltung. Bleibt die Beschreibung künftig stehen, bliebe auch das stehen. Deshalb bekommt Momentanes ein eigenes Feld und der Start-Prompt dieselbe Vorgabe. Neues über eine Figur kommt als dauerhafter Fakt dazu.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Vorgelegt wurden Plan, Regeltext und die Empfehlungen aus dem Eintrag „Planung mit den geloggten Antworten“, mit dem Risiko, dass eine falsch eingeordnete Verletzung fehlt.

### Decided

- Plan, Regeltext und Option B freigegeben (Owner, 2026-12-25). Open from 2026-12-25 (momentane Zustände, einzelne Zustände, Spielstart) resolved. Ziel und Kriterium 2 sind angepasst.

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Neue Bausteine: `ApplyConditionChanges` (Zustände einer Entität, auch am Spielstart), `ReportCleanedItems` (Ereignis `proposal_item_cleaned` mit `momentary_condition` und `unknown_condition`), `wire_condition.py` (gemeinsame Schema-Form). `TASK-102` ergänzt nur Gründe in `CleanCause`.
- Abwägungen beim Umsetzen:
  - `CandidateCondition` nutzt `CandidateLifetime`; „anhaltend“ ist `PERMANENT`, `SCENE` kommt bei Zuständen nicht vor.
  - Wird derselbe Zustand in einem Update beendet und neu genannt, bleibt er unverändert.
  - Ein Fakt oder Zustand, der an einem verworfenen Eintrag hängt, meldet nicht zusätzlich „bereinigt“.
  - `proposal_item_cleaned` hat die Stufe INFO, weil momentane Zustände kein Fehler sind.
- Die Prompts unter `prompts/story.base/others/` sind nicht angepasst; die Spec nennt nur `1.toml` und `sets/*.toml`.
- Ergebnis: Backend ohne PostgreSQL 1809 bestanden, 116 übersprungen; Tools 187 bestanden. Kein Modelllauf.

### Decided

- Noch nichts Neues.

### Open

- Kriterium 4: Messung nachher im Testspiel `TASK-104`.

## 2026-12-25 — Prüfung

### Discussed

- Diff gegen Spec, `story-turn` Regel 4 und `llm-integration` §6a gelesen: keine Abweichung, die Prompt-Texte sind in allen sechs Sätzen wortgleich.
- Zusammengeführter Stand: Backend mit PostgreSQL 16 1915 bestanden, 10 übersprungen (Live-LM-Studio); Tools 187 bestanden.
- Durchlauf mit den geloggten Antworten ohne Modell: unverändert 7 statt 9 neue Einträge. Die alten Antworten kennen die Einordnung der Zustände nicht, deshalb sagt der Durchlauf über deren Wirkung nichts.

### Decided

- Der Status bleibt „In progress“, bis Kriterium 4 im Testspiel gemessen ist.

### Open

- Siehe Kopf.

## 2026-12-25 — Zwei Umsetzungen verglichen

### Discussed

- Eine zweite Session hat `TASK-101` und `TASK-102` gleichzeitig umgesetzt und als Backend 0.6.5 nach `main` gebracht (Notizen und Code dieser Fassung: Commit 697d902). Der Vergleich steht in `TASK-102`.

### Decided

- Die bessere Fassung bleibt (Owner, 2026-12-25); das ist die hier beschriebene. Die andere ist zurückgenommen.
- `TASK-101` ist abgeschlossen (Owner, 2026-12-25); Kriterium 4 wird im Testspiel nachgeholt.

### Open

- Siehe Kopf.
