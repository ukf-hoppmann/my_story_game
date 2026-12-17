# Bild nach Plan erzeugen — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

Scopes: `llm-integration`, `persistence`; Root-Regeln 1 bis 6.

## Ziel

Die Bilderzeugung folgt dem Admin-Plan. Der Spieler löst nur aus. Alles, was ein Bild
ausmacht, wird bei der Anfrage in einen unveränderlichen `ImageGenerationPlan` aufgelöst und am
Bild gespeichert; der Hintergrundlauf ist damit selbsttragend und das Bild reproduzierbar.

## Plan auflösen (`RequestSceneImage`, `application/scene_image/request_scene_image.py`)

- Neue Injected Collaborators: `ImageGenerationSettingReader`, `ImageCatalogReader` (Ports aus
  `application/image_catalog/ports.py`). Entfernt: `SceneImageOptions` und der Parameter `options`
  in `RequestSceneImageRequest`.
- Ablauf: aktive Einstellung lesen. Keine Einstellung: Fallback laut Story-Spec. Sonst Katalog lesen
  und den Plan bauen: `model = model.adapter_name`; `prompt_style = model.prompt_style`; je gewählter
  LoRA `PlannedLora(file, weight, trigger_words)` in Einstellungsreihenfolge; `refine` nur wenn
  `refine_enabled`, mit `PlannedRefine(model = refine_model.adapter_name, strength,
  negative_prompt = refine_negative_prompt der Einstellung, falls das Refine-Modell Guidance > 0 hat)`;
  `negative_prompt = Einstellung`, **nur wenn das Modell Negativ-Prompts annimmt**, d. h. `model.guidance`
  ist gesetzt und größer als 0 (Modelle mit Guidance 0 ignorieren sie); sonst `None`. Dasselbe gilt für den
  Refine-Prompt mit der Guidance des Refine-Modells. Nur im Fallback (kein Katalogeintrag) gelten die Werte
  aus `SceneImageDefaults`. Schlägt eine Referenz
  fehl (Modell oder LoRA nicht mehr im Katalog, Art/Zuordnung ungültig): `SceneImageError(CONFIGURATION,
  "Die Bild-Einstellung passt nicht mehr zum Katalog.")` (kein Bild, kein Modal-Aufruf).
- Seed, Breite, Höhe wie bisher. `SceneImageDefaults` verliert `min_refine_strength`/`max_refine_strength`
  (Konstanten in `image_catalog`), behält `refine`, `refine_model`, `refine_strength` als Fallback und
  bekommt `negative_prompt: str | None`, `refine_negative_prompt: str | None` (vom Composition Root aus
  `ModalSettings` gefüllt).
- `NewSceneImage` und `SceneImageRecord` tragen den Plan: Felder `model`, `prompt_style`, `loras`
  (Tupel `PlannedLora`), `negative_prompt`, `refine`, `refine_model`, `refine_strength`,
  `refine_negative_prompt`, `width`, `height`, `seed` (bestehende bleiben).

## Persistenz

Migration (nächste freie Nummer): `scene_images` bekommt `prompt_style TEXT NULL`,
`loras JSONB NOT NULL DEFAULT '[]'`, `negative_prompt TEXT NULL`, `refine_negative_prompt TEXT NULL`.
Bestehende Zeilen behalten `NULL`/`[]` (Stil unbekannt wird als `SENTENCES` gelesen).
`PostgresSceneImageStore` (`postgres/scene_image_store.py`) schreibt/liest die Felder; die
Reader-Methoden liefern sie im Record.

## Erzeugen (`GenerateSceneImage` und Leaves aus `NEW-bild-umbau`)

- `ComposeImagePrompt` ruft `WriteImagePrompt` auf: `SceneImagePromptResolver.resolve(package, version,
  style = record.prompt_style)`; `genre_style = SceneImageGenreStyleResolver.resolve(..., job.configuration.prompt_profile.genre)`;
  `system_prompts = compose_system_prompts(selection, genre_style, max_words = compact_prompt_max_words nur bei TAGS)`;
  danach `SceneImagePromptPort.write` wie bisher. Bei `TAGS` wird das Ergebnis auf `compact_prompt_max_words`
  Wörter gekürzt.
- Trigger-Wörter: reine Funktion `apply_trigger_words(prompt, style, trigger_words)` in
  `application/scene_image/prompt_sections.py`: Wörter aller geplanten LoRAs in LoRA-Reihenfolge, ohne
  Doppelte (Groß/Klein ignoriert), nur die, die noch nicht im Prompt stehen. `TAGS`:
  `"w1, w2, <prompt>"`; `SENTENCES`: `"w1, w2. <prompt>"`. Gilt nur für den Hauptprompt, nicht für den
  Refine-Prompt. `save_prompts(prompt)` speichert den **gesendeten** Hauptprompt.
- Refine-Prompt (`compact_prompt`): nur wenn `record.refine`. Bei `TAGS` ist es der Hauptprompt **ohne**
  Trigger-Wörter (kein weiterer LLM-Aufruf). Bei `SENTENCES` schreibt `CompactImagePrompt` den Kurzprompt
  wie heute, mit `compose_system_prompts(compact_selection, genre_style, max_words)`.
- `RenderImage` baut `ImageRenderRequest(prompt, seed, width, height, model, loras: tuple[RenderLora, ...],
  negative_prompt, refinement)` mit `RenderLora(file, weight)` und `ImageRefinement(prompt, model, strength,
  negative_prompt)`. Reihenfolge, Fehlerabbildung und „kein automatischer Retry“ bleiben.

## Modal-Adapter (`infrastructure/image/modal.py`)

- Body: `loras: [{"file", "weight"}]` nur wenn nicht leer; `negative_prompt` aus der Anfrage (statt aus
  `ModalSettings`; Fallback `ModalSettings.negative_prompt` entfällt, der Composition Root füllt
  `SceneImageDefaults`); Refine-Body mit `negative_prompt = refinement.negative_prompt`.
- `list_models`, der `/models`-Aufruf, `control_url` für Modelle, `ImageModelInfo` und die Aufteilung in
  Haupt-/Refine-Modelle entfallen aus Port `SceneImageRenderer` und Adapter. (`control_url` bleibt als
  Einstellung bestehen, falls anderweitig genutzt; sonst Konfiguration und Doku bereinigen.)

## API (`api/routers/scene_images.py`, `api/schemas/scene_images.py`)

- `POST /api/v1/runs/{run_id}/scene-images` nimmt **keinen Body** mehr (kein `CreateSceneImageRequestModel`).
- `GET /api/v1/scene-images/capabilities` liefert nur `enabled` und `turn_window` (Felder `models`,
  `refine_models`, `model_listing_failed`, `default_*`, `min/max_refine_strength` entfallen).
  `SceneImageCapabilities` und `ReadSceneImageCapabilities` werden entsprechend verkleinert.
- `SceneImageModel` (Antwort) bekommt `prompt_style: str | None` und `loras: list[{file, weight, trigger_words}]`;
  `refine_model`, `refine_strength`, `model`, `refine` bleiben.
- Breaking Change: Doku (`http-api.md`, Techdoc) nennt sie; es gibt keine Übergangsfelder.

## Composition (`api/app.py`)

`_compose_scene_images` verdrahtet Reader-Ports, Resolver, Leaves und Defaults (inkl. Negativ-Prompts aus
`ModalSettings`). Ist `ApiDependencies.image_catalog` gesetzt, wird derselbe Store genutzt.

## Nicht anfassen

Katalog-Parser, Admin-API, Prompt-Paket (außer den vom Resolver gelieferten Typen), Frontend.

## Tests (Test zuerst)

Planauflösung: Fallback; Einstellung mit LoRAs und Refine; Referenzfehler; Negativ-Prompt nur bei Guidance über 0 (Modell mit Guidance 0 und mit unbekannter Guidance: `None`; Refine-Modell getrennt).
Sequenz je Stil mit Doubles: SENTENCES ohne Refine (ein Prompt-Aufruf), SENTENCES mit Refine (Prompt, Kurzprompt),
TAGS ohne/mit Refine (ein Prompt-Aufruf, kein Kurzprompt); Systemprompts enthalten Einschränkungen,
Zusatz-Prompt, Genre-Stil in fester Reihenfolge; Trigger-Wörter (Reihenfolge, Doppelte, schon enthalten,
beide Stile). Modal-Adapter: Body mit/ohne `loras`, Negativ-Prompts, Refine-Body. Store: Roundtrip der neuen
Felder. API: kein Body, kleinere Capabilities, Antwortfelder. Der Test `tests/infrastructure/llm/openai_compatible/test_scene_image_adapters.py`
und die Szenenbild-API-Tests werden angepasst, nicht gelöscht.

## Dokumentation

Techdoc `docs/techdocs/operations/szenenbilder.md` (Ablauf, Stile, Trigger-Wörter, Plan),
`docs/techdocs/configuration.md` (`[scene_image]` ist nur noch Fallback), `docs/development/interfaces/http-api.md`
und `llm-integration.md`, Kataloge.

## Abbruch / Rückfrage

Stoppen und fragen, wenn eine Annahme über Modal (Feldnamen, Gewichtsbereich) nicht zu
`image_refiner/generator/server.py` passt.
