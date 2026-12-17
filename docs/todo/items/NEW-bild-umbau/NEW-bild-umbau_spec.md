# Szenenbild-Erzeugung als Composite umbauen — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

## Was und warum

`application/scene_image/generate_scene_image.py` enthält Reihenfolge, Verzweigung
(Kurzprompt nur bei `record.refine`) und Fehlerabbildung in einer Klasse. Die
folgenden Tasks würden dort weitere Verzweigungen ergänzen. Dieser Task zerlegt die
Klasse **ohne Verhaltensänderung** (Architektur Regel 1, 4, 6: Refactoring behält die
Charakterisierungstests).

## Ziel-Struktur

- `GenerateSceneImage` (Top-Level Composite) behält Konstruktor-Idee, `apply(job: SceneImageJob)`
  und das Ergebnis `OperationResult[SceneImageRecord, SceneImageError]`. Es schreibt Fehler
  weiter über `SceneImageWriter.fail` an das Bild und liefert `Failure` nur zum Loggen.
- `ComposeImagePrompt` (Composite Level 1), Request `ComposeImagePromptRequest(job)`, Erfolg
  `ComposedImagePrompts(prompt: str, compact_prompt: str | None)`. Delegiert an:
  - `WriteDetailedImagePrompt` (Leaf): löst die Aufgabe über `SceneImagePromptResolver`, ruft
    `SceneImagePromptPort.write`, mappt Fehler wie heute (`CONFIGURATION`, `PROMPT_FAILED`).
  - `CompactImagePrompt` (Leaf): nur wenn `record.refine`; ruft `CompactImagePromptPort.compact`,
    kürzt auf `compact_prompt_max_words`.
- `RenderImage` (Leaf): baut `ImageRenderRequest` aus Record und Prompts, ruft
  `SceneImageRenderer.render`, mappt Fehler zu `RENDER_FAILED`.
- Das Speichern der Prompts (`save_prompts`) und das Abschließen (`complete`) bleiben im Composite
  (Reihenfolge sichtbar), `STORE_UNAVAILABLE` wie heute.

Die Konstruktoren nehmen die Leaves (Constructor Injection); `_compose_scene_images` in
`api/app.py` verdrahtet sie. `SceneImageOperations` bleibt in Form und Feldnamen gleich.

## Nicht anfassen

Request-Pfad (`RequestSceneImage`), Ports, Adapter, API, Frontend, Migrationen, Prompts.
Keine neue Konfiguration, keine neuen Felder.

## Tests

Zuerst Charakterisierungstests (vorhandene in `tests/application/` und `tests/api/test_scene_images_*`
prüfen und ergänzen) für: Reihenfolge Prompt, Kurzprompt (nur bei Refine), `save_prompts`,
`render`, `complete`; Kürzung auf Maximalwörter; je Fehlerart ein Test (`CONFIGURATION`,
`PROMPT_FAILED` für Prompt und Kurzprompt, `RENDER_FAILED`, `STORE_UNAVAILABLE`); ohne Refine
kein Kurzprompt-Aufruf und `refinement=None`. Sie laufen vor und nach dem Umbau unverändert
grün. Zusätzlich je Leaf ein kleiner Test mit Doubles an seinen Ports.
Architekturtest (`tests/architecture`) bleibt grün.

## Dokumentation

`docs/development/interfaces/catalog-application.md` nennt die neuen Operationen; Techdoc
`docs/techdocs/operations/szenenbilder.md` beschreibt den Ablauf unverändert, mit den neuen Namen.

## Abbruch / Rückfrage

Wenn ein bestehender Test beim Umbau geändert werden müsste, stoppen und fragen.
