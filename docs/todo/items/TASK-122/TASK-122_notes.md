# TASK-122 — Play-Ansicht in eigenständige Teile zerlegen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Frontend 0.7.7. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts für diesen Task; gesammelt in STORY-025: zwei Funde im Spielbildschirm. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Aufteilung in vier Hooks und vier Komponenten (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-122_spec.md; `Frontend-Web/src/routes/Play/Play.tsx`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Abschluss (f3f0962579ea)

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

## 2026-12-26 — Umsetzung

### Discussed

- `Play.tsx`: 709 → 344 Zeilen; Bedienung und Aussehen unverändert, `Play.test.tsx` unverändert. Vitest 419 bestanden, `tsc -b` und `oxlint` ohne Meldung.
- Über die Tabelle hinaus: Hook `useActionDraft` (Text, gewählter Vorschlag, Mitwachsen des Felds), Regel `allowedActions` (Architektur: Rechnen nicht in Komponenten), `TurnActions`. Die Meldung zum abgelehnten Zug gehört zum Teil „Eingabe“.
- Gemerkte Wahl liegt als `useStoredChoice` in `utils/`: kennt keine Ansicht und ist von jeder Ebene aus nutzbar.
- Bildvergleich (1280 und 420 px, abgefangenes Backend): 42 Zustände mit identischem HTML; einzelne Bilder schwanken in der Kantenglättung, auch zwischen zwei Läufen des alten Stands. Ohne Szenenbilder und ohne Bild des Reiters Story-Einstellungen.

### Decided

- Nichts Neues.

### Open

- Fehler im heutigen und alten Verhalten: Nach dem Wechsel zu „Welt“ und zurück ist ein mehrzeiliges Eingabefeld nur noch eine Zeile hoch, bis man tippt. Bewusst nicht behoben.

## 2026-12-26 — Merge mit `main`

### Discussed

- `TASK-124` ist auf die Teile verteilt: `allowedActions` liefert `offersContinue`, `ActionArea` hat einen Knopf und kein Enter bei leerem Feld, `TextFeed` und `ChatFeed` zeigen Passagen, `PassageActions` und `LineReplayButton` liegen in `TurnActions.tsx`, `placeOpenPrompt` in `passages.ts`.
- `Play.test.tsx` von `main` ist unverändert grün; Vitest 451 bestanden, `tsc -b` und `oxlint` ohne Meldung. `Play.tsx` hat 362 Zeilen (vorher auf dem Branch 344).
- Im Browser bei 1280 und 420 px mit nachgestellter API angesehen: Text und Chat, Weitererzähltes, Neu-Erzählen, laufender und gescheiterter Zug.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-122` ist abgeschlossen (Owner).

### Open

- Nichts für diesen Task. In den Notizen von `STORY-025` gesammelt: zwei Funde im Spielbildschirm.
