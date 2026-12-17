# Admin-Bildeinstellung — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

## Ziel

Der Admin legt fest, womit Bilder entstehen. Die Einstellung ist versioniert (append-only, eine
aktive Version), wie `llm_task_settings`. Ohne Version gilt der Fallback (siehe Story-Spec).

## Typen und Regeln (`application/image_catalog/`)

`ImageGenerationSetting` und `ImageGenerationSettingVersion` laut Story-Spec. Reine Funktion
`validate_image_generation_setting(setting, models, loras) -> tuple[ImageSettingProblem, ...]`
(leer = gültig); `ImageSettingProblem(kind, message)` mit `ImageSettingErrorKind`:
`UNKNOWN_MODEL`, `UNKNOWN_LORA`, `LORA_NOT_COMPATIBLE`, `WEIGHT_OUT_OF_RANGE`, `DUPLICATE_LORA`,
`TOO_MANY_LORAS`, `INVALID_MAX_LORAS`, `INVALID_REFINE`, `INVALID_VALUE`, `STORE_UNAVAILABLE`.

1. `model_key` existiert im Katalog.
2. `max_loras` liegt in `1..MAX_LORAS_LIMIT`; `len(loras) <= max_loras`.
3. Jede LoRA existiert; keine Datei doppelt; `lora.kind == model.lora_kind` (bei `lora_kind is None`
   sind LoRAs unzulässig) und `model.key in lora.model_keys`.
4. Gewicht je LoRA in `[min_strength or DEFAULT_MIN_WEIGHT, max_strength or DEFAULT_MAX_WEIGHT]`.
5. Refine: ist `refine_model_key` gesetzt, muss das Modell existieren und `"sdxl_refine"` in den
   `capabilities` haben. Ist `refine_enabled`, muss `refine_model_key` gesetzt sein.
   `refine_strength` in `MIN_REFINE_STRENGTH..MAX_REFINE_STRENGTH`.
6. Negativ-Prompts: getrimmt, leer wird `None`, höchstens 2000 Zeichen. Sie werden auch dann gespeichert,
   wenn das Modell sie nicht auswertet (Standard-Guidance nicht über 0), damit ein Modellwechsel sie nicht
   verliert; ob sie wirken, entscheidet erst die Planauflösung (`NEW-bild-erzeugung`).
Sensible LoRAs sind für den Admin zulässig; der Marker wird nur angezeigt.

## Operationen (`application/image_catalog/`, `apply` laut Operation Contract)

- `GetImageGenerationSetting.apply(GetImageGenerationSettingRequest())` -> `ImageGenerationSettingVersion | None`.
- `UpdateImageGenerationSetting.apply(UpdateImageGenerationSettingRequest(setting, editor))` ->
  `ImageGenerationSettingVersion`; lädt den Katalog über `ImageCatalogReader`, prüft (Failure bei Problemen
  mit dem **ersten** Problem als `ImageSettingError(kind, message)`), hängt eine Version an
  (`ImageGenerationSettingWriter.append`, deaktiviert die bisherige atomar).
- `ListImageGenerationSettingHistory.apply(...)` -> neueste zuerst.
- Ports (anwendungseigen): `ImageGenerationSettingReader.active() / history()`,
  `ImageGenerationSettingWriter.append(new: NewImageGenerationSettingVersion)`; Fehler `ImageSettingStoreError`.
- Zusammengefasst in `ImageCatalogOperations` (aus Task `NEW-bild-katalog`, hier um `get_setting`,
  `update_setting`, `setting_history` erweitert).

## Persistenz

Migration (nächste freie Nummer nach der des Katalogs): Tabelle `image_generation_settings(version_id UUID PK,
model_key, loras JSONB, max_loras, refine_enabled, refine_model_key NULL, refine_strength, negative_prompt NULL,
refine_negative_prompt NULL, created_at, created_by NULL, is_active)`, Unique-Index auf `is_active` (genau eine aktive,
Muster `llm_task_settings_one_active_idx`). `PostgresImageGenerationSettingStore`
(`postgres/image_setting_store.py`). Kein Seed, kein Zurücksetzen (ohne Version gilt der Fallback).

## Admin-API (`api/routers/admin_image.py`, Schemas `api/schemas/admin_image.py`, in `routers/__init__.py` eingebunden)

Alle Endpunkte mit `Depends(require_admin)`; Editor wie in `admin_models`: `caller.username or caller.initiator.subject`.

- `GET /api/v1/admin/image/catalog` -> `{models: [...], loras: [...]}` (alle Felder aus den Typen).
- `POST /api/v1/admin/image/catalog/import` Body `{ "toml": str }` (1 bis 1 048 576 Zeichen) ->
  `{models_added, models_updated, loras_added, loras_updated, skipped: [{kind, key, reason}]}`;
  `INVALID_DOCUMENT` gibt 422.
- `GET /api/v1/admin/image/setting` -> `{ "setting": null }` oder `{ "setting": {version_id, created_at, created_by, ...Felder} }`.
- `PUT /api/v1/admin/image/setting` Body = Felder der Einstellung -> neue Version; Regelverstoß 422 mit
  `kind` und `message`; `UNKNOWN_MODEL`/`UNKNOWN_LORA` ebenfalls 422.
- `GET /api/v1/admin/image/setting/history` -> `{versions: [...]}`.
Fehlerabbildung über `api/errors.py` (typisierte Fehler, kein Provider-/DB-Text nach außen).
`ApiDependencies.image_catalog` ist `None`, wenn Szenenbilder deaktiviert sind: Endpunkte antworten dann
503 mit Hinweis (Muster: `_operations` in `admin_models.py`).

## Nicht anfassen

Szenenbild-Erzeugung (kommt in `NEW-bild-erzeugung`), Frontend, Prompt-Paket.

## Tests (Test zuerst)

Reine Regeln: eine Tabelle von Fällen je Regel 1 bis 6 (gültig, Grenzwerte, jede Verletzung). Operationen
mit Test-Doubles (Muster `tests/application/model_settings_double.py`): Erfolg, jedes Problem, Store-Fehler,
Historie, atomares Anhängen. Store gegen Postgres: eine aktive Version, Historie, Reihenfolge der LoRAs
bleibt erhalten. API (Muster `tests/api/test_admin_models.py`): 403 ohne Admin, 401 ohne Token, Erfolg, 422,
Import-Zählung, `setting: null`, OpenAPI-Beschreibung (`tests/api/test_openapi.py`).

## Dokumentation

`docs/development/interfaces/http-api.md`, `catalog-api.md`, `catalog-application.md`; Techdoc
`docs/techdocs/interfaces.md` (Endpunkte).

## Abbruch / Rückfrage

Stoppen, wenn eine Regel aus der Liste dem Katalogformat widerspricht.
