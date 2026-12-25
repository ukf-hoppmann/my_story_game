# TASK-101 — Grundbeschreibung schützen

## State

- Goal/Status: Plan und Regeltext freigegeben, Umsetzung in eigener Session gestartet. (2026-12-25)
- Next step: Ergebnis prüfen und zusammenführen, danach `TASK-102` starten. (2026-12-25)
- Open:
  - Kriterium 4 (Messung nachher) braucht das Testspiel `TASK-104` (2026-12-25)
- Decided:
  - Momentane Zustände werden nicht gespeichert, auch nicht am Spielstart (Owner, 2026-12-25)
  - Zustände werden einzeln ergänzt und beendet (Owner, 2026-12-25)
  - Umsetzung in neuer Session mit Sonnet (Owner, 2026-12-25)
- References: Spec TASK-101_spec.md; STORY-024, TASK-102, TASK-083, TASK-095, TASK-079, TASK-105

State confirmed after entry 2026-12-25 — Freigabe (b7762ff52549)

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
