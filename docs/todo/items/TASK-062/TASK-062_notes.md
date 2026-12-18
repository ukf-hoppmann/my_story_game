# TASK-062 — Button „Ab hier neu erzählen“ im Frontend

## State

- Goal/Status: Abgeschlossen; der Eigentümer hat am 2026-12-17 bestätigt. Umgesetzt als Icon-Button, der den alten Prompt in das Eingabefeld übernimmt (kein Dialog); Frontend-Tests (275) und `tsc -b` grün; kein Browser-Check mit echtem Backend (2026-12-18).
- Next step: Keiner; der Browser-Check mit echtem Backend steht weiter aus.
- Open:
  - Browser-Check mit echtem Backend steht aus (2026-12-17)
- Decided:
  - Icon-Button mit Hovertext an jedem abgeschlossenen Prompt (Fließtext- und Chat-Ansicht) und an der offenen `failed`-Eingabe über den Slot `actions` von `PromptEntry` (2026-12-17)
  - Sichtbar nur bei genau einem Mitglied (`game_run.members.length === 1`) und ohne laufende Eingabe (2026-12-17)
  - Der Klick schreibt den alten Prompt in das Eingabefeld; darüber steht ein Hinweis mit der Zahl der später archivierten Züge (bei `failed` ohne Zahl) und „Abbrechen“; ein leerer Text wird nicht abgesendet. Der frühere `ReplayDialog` ist entfernt, Commit eb65f70 (2026-12-17)
  - Absenden ruft `replayInput` mit dem Text auf; „unverändert“ erkennt das Backend am gleichen Text (2026-12-17)
  - Nach Erfolg: Run neu laden, zurückgegebene `input_id` wie ein Hintergrund-Zug abfragen; die Mutation legt dafür einen `pending`-Eintrag im Abfrage-Cache ab (2026-12-17)
  - Fehler über `ErrorBanner` mit Texten für die Fehlercodes des Neu-Erzählens; bei Fehler wird der Run neu geladen (2026-12-17)
  - Nur deutsche Texte (2026-12-17)
- References: Spec STORY-017_spec.md; `TASK-059`; `TASK-061`; `STORY-017`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (824936a102f9)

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

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf nannte noch `ReplayDialog`, „wartet auf Bestätigung“ und einen offenen Eigentümerschritt, obwohl der Task bestätigt und abgeschlossen ist und der Dialog durch den Icon-Button ersetzt wurde (eb65f70). Abgeglichen mit `Frontend-Web/src/routes/Play/Play.tsx`.
- Die Abschlusskriterien 2 und 3 nennen weiter „Dialog“ und „Bestätigung“; ihr Wortlaut bleibt nach dem Abschluss-Beschluss vom 2026-12-17 unverändert. Praktisch erfüllt: Prompt vorausgefüllt und bearbeitbar, Hinweis auf archivierte Züge, Absenden startet einen Hintergrund-Zug.

### Decided

- Kopf korrigiert (Status, nächster Schritt, Ersatz des Dialogs durch den Icon-Button); `Summary` im Archiv-Eintrag ergänzt, die der Abgleich im Viewer verlangte.

### Open

- Browser-Check mit echtem Backend steht aus (2026-12-17)
