# NEW-handlung-ausfuehren — Erzählung führt die genannte Handlung aus

## State

- Goal/Status: Freigegeben, Umsetzung läuft. (2026-12-25)
- Next step: Umsetzung in dieser Session, danach Testspiel. (2026-12-25)
- Open:
  - Nichts
- Decided:
  - Plan und Regeltext freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec NEW-handlung-ausfuehren_spec.md; STORY-024, TASK-104 (Vorschlag V1), STORY-018

State confirmed after entry 2026-12-25 — Freigabe (b1f61a3b58cf)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): In zwei von drei Zügen geschah die genannte Handlung nicht (Einpacken, Verlassen des Raums), im dritten nur zum Teil. Einmal wiederholte der Text nur die Eingabe. Der Schauplatzwechsel kam dadurch schon in der Geschichte zu spät.
- Ursache: Der Prompt sagt nur, dass die Handlung auf die Eingabe „reagieren“ soll. Das lässt offen, ob sie auch geschieht.
- Kernfrage: Wo steht die Vorgabe?

| Weg | Für | Gegen |
|---|---|---|
| Ein Absatz in `story_generation`, in allen Prompt-Sets gleich (Empfehlung) | gilt bei jedem Genre und jeder Einstellung, leicht zu prüfen | sechs Dateien |
| Eigene Direktive im Prompt-Paket | eine Stelle je Datei, im Admin einzeln änderbar | ebenfalls je Datei nötig, dazu eine neue Kennung im Paketformat |
| Text der Tempo- oder Agency-Optionen ändern | kein neuer Text | wirkt nur bei dieser Einstellung |

- Widerspruch zu vorhandenen Texten geprüft: „Lege keine Spielerentscheidung fest“ und die Agency-Optionen bleiben gültig, denn der Absatz betrifft nur, was der Spieler selbst genannt hat. Andere Figuren behalten ihre eigene Entscheidung; das regelt `npc_agency`, und der Absatz nimmt sie ausdrücklich aus.
- Die Wirkung lässt sich ohne das Modell des Owners nicht messen.

### Decided

- Der Owner hat Anlegen und Planen beauftragt (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Plan für alle vier Tasks mit den genauen Regelsätzen vorgelegt. Empfehlung: hier nacheinander, weil mehrere Abschnitte dieselben Dateien ändern.

### Decided

- Der Owner gibt Plan und Regelsätze frei: „Plan hier umsetzen“ (2026-12-25).

### Open

- Siehe Kopf.
