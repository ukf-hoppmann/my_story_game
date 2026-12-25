# TASK-067 — Bildprompt-Paket: Stil-Aufgaben, Zusatz-Prompt, Einschränkungen und Bildstil je Genre

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in e7658cd. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Neue Aufgabe `scene_image_prompt_tags`, Direktiven `image_additions`/`image_restrictions`, Eintragstyp `image_style` für Genre-Stile. (2026-12-17)
  - Option archivieren behält den Bildstil, endgültiges Löschen entfernt ihn. (2026-12-17)
  - Direktiven dürfen leeren Text haben; `image_additions` und `image_restrictions` starten leer, also ohne Einschränkung für Bilder. (2026-12-17)
  - Umgesetzt in `PromptEntry`, der Prüfung in `system_prompts` (Migration 013), den Admin-Schemas und dem Loader. (2026-12-17)
  - Alle ausgelieferten Prompt-Sätze enthalten die drei Bild-Aufgaben, beide Direktiven und einen Bildstil je Genre, auch für `romance`. (2026-12-25)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `docs/techdocs/operations/szenenbilder.md`; Vorschlag zur Altersvorgabe in `TASK-080`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (e24f849b6302)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Neue Aufgabe `scene_image_prompt_tags`, Direktiven `image_additions`/`image_restrictions`, Eintragstyp `image_style` für Genre-Stile.
- Option archivieren behält den Bildstil, Löschen entfernt ihn.
- Startwerte der Direktiven: Einschränkung „nur eindeutig Erwachsene, keine realen Personen“, Zusatz „keine zusätzlichen Wünsche“.

### Open

- Startwerte der Direktiven zur Bestätigung durch den Owner (2026-12-17)

## 2026-12-17 — Rückmeldungen des Owners

### Discussed

- Owner möchte leere Startwerte; Platzhaltertext verworfen.

### Decided

- Direktiven dürfen leeren Text haben; `image_additions` und `image_restrictions` starten leer.
- Änderung betrifft `PromptEntry`, die Prüfung in `system_prompts`, die Admin-Schemas und den Loader.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Aus dem Kopf entfernt: die Startwerte „nur eindeutig Erwachsene, keine realen Personen“ und „keine zusätzlichen Wünsche“. Der Owner hat sie am 2026-12-17 durch leere Direktiven ersetzt; so werden sie auch ausgeliefert.
- Eine feste Altersvorgabe auch für das Szenenbild ist in `TASK-080` (2026-12-24) vorgeschlagen und nicht entschieden.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
