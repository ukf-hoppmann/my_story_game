# TASK-122 — Play-Ansicht in eigenständige Teile zerlegen

## State

- Goal/Status: Vorgehen vom Owner bestätigt, Umsetzung steht an. (2026-12-26)
- Next step: Umsetzen. (2026-12-26)
- Open: nichts
- Decided:
  - Aufteilung in vier Hooks und vier Komponenten (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-122_spec.md; `Frontend-Web/src/routes/Play/Play.tsx`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Freigegeben, neuer Stand von `main` (af035895275c)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `Play.tsx` hat 683 Zeilen, davon 582 in der Komponente `Play`. Sie erledigt mindestens sechs Aufgaben:
  1. laufenden Zug verfolgen (Abfrage alle zwei Sekunden, vier zusammenhängende Zustände)
  2. „Ab hier neu erzählen“
  3. Eingabefeld und Vorschläge
  4. Scrollposition und sichtbarer Zug
  5. gemerkte Einstellungen im Browser
  6. Anzeige von Geschichte, Welt, Chronik und Einstellungen
- Innerhalb der Datei doppelt: vier fast gleiche Navigationsblöcke (ab Zeile 364) und zwei gleiche Paare zum Laden und Speichern im `localStorage` (Zeilen 43 bis 75).
- `oxlint` warnt an zwei Stellen dieser Datei vor `setState` direkt in einem Effect. Beim Herauslösen mit auflösen.
- Größter Gewinn bei kleinstem Risiko: zuerst den laufenden Zug in einen Hook ziehen, danach die Navigation.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Aufteilung

### Discussed

| Teil | Art | Aufgabe |
|---|---|---|
| Laufender Zug | Hook | verfolgt die Eingabe, bis der Zug fertig oder gescheitert ist; meldet „fertig“ einmal |
| Neu erzählen | Hook | gemerkte Eingabe, Abbrechen, Absenden |
| Lesefenster | Hook | Scrollposition und sichtbarer Zug |
| Gemerkte Wahl | Hook | liest und speichert eine Einstellung im Browser; ersetzt die zwei doppelten Paare |
| Navigation | Komponente | ein Eintrag, viermal benutzt |
| Eingabe | Komponente | Textfeld, Vorschläge, Hinweis und Fehler zum Neu-Erzählen |
| Geschichte als Text, Chronik | Komponenten | nur Anzeige, wie `ChatFeed` |

- `Play.tsx` lädt das Spiel, setzt die Teile zusammen und wählt die Ansicht.
- Absicherung: Die 48 Testfälle in `Play.test.tsx` bleiben inhaltlich unverändert. Jeder Hook und jede Komponente bekommt eigene Tests, vor dem Herauslösen geschrieben.
- Die zwei Lint-Warnungen (`setState` im Effect) werden dabei aufgelöst.
- Beobachtet, nicht Teil des Tasks: Der Eintrag „Ziele“ in der Navigation hat keine Funktion.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Freigegeben, neuer Stand von `main`

### Discussed

- Aufteilung vorgelegt.
- Mit dem Weiter-Knopf (Frontend 0.7.1) hat `Play.tsx` 709 Zeilen, davon 608 in der Komponente, und `Play.test.tsx` 56 statt 48 Testfälle. Der Knopf gehört zum Teil „Eingabe“, die Aufteilung bleibt sonst gleich.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.
