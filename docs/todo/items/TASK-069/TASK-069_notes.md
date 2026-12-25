# TASK-069 — Frontend: Spieler-Knopf ohne Auswahl und Admin-Seite „Bilder“

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in eea0375 und d3f237a. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open:
  - Browser-Check der Admin-Seite „Bilder“ mit echtem Katalog steht aus; Kriterium 1 von `TASK-041` deckt ihn ab (2026-12-25)
- Decided:
  - Spieler wählen nichts: Ein Bild-Icon unter jedem Abschnitt erzeugt eine neue Version, dazu kommt die Statusanzeige; der große Button ist entfernt. (2026-12-25)
  - Admin: Bereich „Bilder“ und Erweiterung der Prompt-Einstellungen um Direktiven und Bildstil je Genre. (2026-12-17)
  - Der Bereich „Bilder“ enthält auch die Automatik „alle x Züge“ (`TASK-039`), auch ohne Katalog. (2026-12-25)
  - LoRA-Zeilen mit Stärke, einklappbarer Beschreibung und wählbaren Trigger-Wörtern. (2026-12-25)
  - Negativ-Prompt-Felder sind bei Guidance 0 deaktiviert mit Hinweis; der Text bleibt gespeichert. (2026-12-17)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `TASK-039`; `TASK-041`; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (2b398d943a09)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Spieler: nur Knopf und Status.
- Admin: Bereich „Bilder“ und Erweiterung der Prompt-Einstellungen um Direktiven und Bildstil je Genre.

### Open

- Keine.

## 2026-12-17 — Rückmeldungen des Owners

### Discussed

- Bedienung zum Negativ-Prompt.

### Decided

- Negativ-Prompt-Felder sind bei Guidance 0 deaktiviert mit Hinweis; der Text bleibt gespeichert.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Überholt: Der eine Erzeugen-Knopf (`SceneImageControls`) wurde durch das Icon je Abschnitt ersetzt (318e32a, 2ba40c2). Ziel und Kriterien im Archiv sowie die Spec behalten den damaligen Wortlaut.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
