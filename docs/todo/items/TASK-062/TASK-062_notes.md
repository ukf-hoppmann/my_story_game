# TASK-062 — Button „Ab hier neu erzählen“ im Frontend

## State

- Goal/Status: Umgesetzt und verifiziert (Frontend-Tests, `tsc -b`, oxlint ohne neue Warnung); kein Browser-Check; wartet auf Bestätigung.
- Next step: Eigentümer bestätigt; danach `STORY-017`.
- Open:
  - Browser-Check mit echtem Backend steht aus (2026-12-17)
- Decided:
  - Button an jedem abgeschlossenen Prompt (Fließtext- und Chat-Ansicht) und an der offenen `failed`-Eingabe über den Slot `actions` von `PromptEntry` (2026-12-17)
  - Sichtbar nur bei genau einem Mitglied (`game_run.members.length === 1`) und ohne laufende Eingabe (2026-12-17)
  - Neue Komponente `ReplayDialog` mit vorausgefülltem Prompt; Hinweis „N spätere Züge werden archiviert“ (Mehrzahl über i18n), bei `failed` kein Hinweis; leerer Text lässt sich nicht bestätigen (2026-12-17)
  - Der Dialog sendet immer den Text; „unverändert“ erkennt das Backend am gleichen Text (2026-12-17)
  - Nach Erfolg: Run neu laden, zurückgegebene `input_id` wie ein Hintergrund-Zug abfragen (2026-12-17)
  - Fehler im Dialog über `ErrorBanner` mit Texten für die sechs Fehlercodes; bei Fehler wird der Run neu geladen (2026-12-17)
  - Nur deutsche Texte (2026-12-17)
- References: Spec STORY-017_spec.md; `TASK-059`; `TASK-061`; `STORY-017`

State confirmed after entry 2026-12-17 — Abschluss (826b35f6ae1b)

## 2026-12-17 — Umsetzung

### Discussed

- Es gibt keinen gemeinsamen Dialog-Baustein im Katalog; nur die Lightbox hat eine eigene Modal-Struktur. Ein neuer `ReplayDialog` ist daher eigenständig, mit Escape, Backdrop und Abbrechen. Ihn zu verallgemeinern wäre ohne zweiten Nutzer verfrüht.
- Gleiche `input_id` bei unverändertem Text: Der Abfrage-Cache hält für diese ID noch das alte `done`, was das Polling sofort beenden und den neuen Lauf als fertig behandeln würde. Gewählt: Die Mutation legt nach der Antwort einen `pending`-Eintrag im Cache ab (`upsertQueryData`); Alternative (Cache-Tag und Neuabfrage) hätte kurz noch das alte Ergebnis gezeigt.
- Mitgliederzahl kommt aus `game_run.members` des Spieldokuments.

### Decided

- Siehe Kopf. Der erste Abruf nach dem Neu-Erzählen kommt erst nach 2 s (Polling-Intervall), weil der Cache vorbelegt ist.

## 2026-12-17 — Abschluss

### Discussed

- Nach der Umsetzung wurde der Dialog durch einen Icon-Button ersetzt, der den Prompt in das Eingabefeld übernimmt (Commit eb65f70). Kriterium 2 und 3 nennen noch den Dialog; der Eigentümer hat den Abschluss in Kenntnis dieser Änderung beauftragt.

### Decided

- `TASK-062` ist abgeschlossen; Wortlaut der Kriterien bleibt unverändert, der Browser-Check mit echtem Backend steht weiter aus.
