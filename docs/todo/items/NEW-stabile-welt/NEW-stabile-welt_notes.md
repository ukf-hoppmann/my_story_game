# NEW-stabile-welt — Stabile Welt: Figuren, Orte und Gegenstände nur einmal

## State

- Goal/Status: Story und Tasks angelegt, Regel eingetragen, Spec steht; nichts umgesetzt. (2026-12-24)
- Next step: Stand von `TASK-055` übernehmen, dann `NEW-namenssperre` und `NEW-dubletten-kennzahlen` planen. (2026-12-24)
- Open:
  - Wie der Stand von `TASK-055` zur Basis wird: erst nach `main` mergen oder in den Arbeitsbranch übernehmen (2026-12-24)
  - Zwei gleichnamige neue Entitäten im selben Vorschlag, auch bei Spielbeginn: Die Regel deckt nur Vorhandenes ab (2026-12-24)
  - Soll das Vergleichs-Tool Züge aus einem Export-ZIP lesen? Ohne das ist die Messung nach dem Leeren der Datenbank nicht wiederholbar (2026-12-24)
- Decided:
  - Stabilität geht vor Steckbrief und Charakterentwicklung (Owner, 2026-12-24)
  - Namensregel freigegeben und in `story-turn` Regel 4 und `llm-integration` §6 eingetragen (Owner, 2026-12-24)
  - Kein Zusammenführen vorhandener Dubletten: Das Spiel ist im Aufbau, die Datenbank kann geleert werden (Owner, 2026-12-24)
  - `same_as` nur, wenn die Messung nach dem Register noch Dubletten zeigt (2026-12-24)
- References: Spec NEW-stabile-welt_spec.md; TASK-083 (Befunde und Vorschläge M1 bis M4), STORY-020, STORY-022, TASK-055, TASK-079

State confirmed after entry 2026-12-24 — Anlage aus TASK-083 (decc45cef26d)

## 2026-12-24 — Anlage aus TASK-083

### Discussed

- Befunde und Ursachen stehen in `TASK-083` (Eintrag „Dubletten und Belangloses“ vom 2026-12-24) und werden hier nicht wiederholt. Kurz: Vorhandenes fehlt im Weltausschnitt der Extraktion, und die Freigabe legt Gleichnamiges ungeprüft an.
- Zuordnung: M1 = `NEW-ausschnitt-register`, M2 und M4 = `NEW-namenssperre`, M3 = `NEW-same-as`, Messung = `NEW-dubletten-kennzahlen`. Paket 2 (M5 bis M8) liegt bei `STORY-022`.
- Automatisches Zusammenführen nach Ähnlichkeit ist verworfen: Ein gleiches Hauptwort erkannte zwar alle fünf Lampen-Dubletten, schlägt aber auch bei Verschiedenem an. Es dient nur als Verdachtszahl in der Messung.
- Die geloggten Antworten des ausgewerteten Laufs enthalten Story-Text. Für Tests werden daraus erfundene Beispiele gleicher Form gebaut; der Text selbst kommt nicht ins Repository.

### Decided

- Der Owner hat Story, Tasks und Namensregel beauftragt (2026-12-24).
- Paket 3 (vorhandene Dubletten zusammenführen) entfällt (Owner, 2026-12-24).

### Open

- Siehe Kopf.
