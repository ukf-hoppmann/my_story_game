# NEW-bild-promptpaket — Bildprompt-Paket: Stil-Aufgaben, Zusatz-Prompt, Einschränkungen und Bildstil je Genre

## State

- Goal/Status: Umgesetzt, verifiziert und bestätigt; abgeschlossen (Commit e7658cd, 2026-12-18).
- Next step: Keiner; der Live-Test gegen Modal läuft über `TASK-041` und braucht die Kostenfreigabe des Eigentümers.
- Open: Keine.
- Decided:
  - Neue Aufgabe `scene_image_prompt_tags`, Direktiven `image_additions`/`image_restrictions`, Eintragstyp `image_style` für Genre-Stile. (2026-12-17)
  - Option archivieren behält den Bildstil, Löschen entfernt ihn. (2026-12-17)
  - Startwerte der Direktiven: Einschränkung „nur eindeutig Erwachsene, keine realen Personen“, Zusatz „keine zusätzlichen Wünsche“. (2026-12-17)
  - Direktiven dürfen leeren Text haben; `image_additions` und `image_restrictions` starten leer. (2026-12-17)
  - Änderung betrifft `PromptEntry`, die Prüfung in `system_prompts`, die Admin-Schemas und den Loader. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-18 — Umsetzung abgeglichen und bestätigt (e2ea4557174e)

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

## 2026-12-18 — Umsetzung abgeglichen und bestätigt

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“. Die Umsetzung steht auf main (siehe Kopf) und wurde gegen die Abschlusskriterien geprüft: Klassen, Migrationen, Endpunkte, Beispielkatalog, `.gitignore`, Tests und Doku sind vorhanden; Backend 1114 Tests (106 ohne Postgres übersprungen) und Frontend 275 Tests grün.

### Decided

- Task vom Eigentümer bestätigt, abgeschlossen.
