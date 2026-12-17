# Bildkatalog: Typen, TOML-Parser, Persistenz und Import — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

## Ziel

Der Katalog der Bildmodelle und Bild-LoRAs ist Anwendungswissen in der Datenbank. Er wird aus
einer lokalen TOML-Datei importiert, die nicht ins Repo gehört. Modal wird dafür nicht gefragt.

## Dateiformat (Quelle: gemeinsame Katalogdatei mit `image_refiner`)

```toml
[settings]                         # wird vom Story-Game gelesen und ignoriert (nur validiert: 1..10)
max_loras = 6

[template."juggernaut-xl-ragnarok.modal"]
name = "..."; kind = "t2i"; adapter = "modal"; adapter_name = "juggernaut-xl-ragnarok"
prompt_style = "style.sdxl"
defaults = { steps = 30, guidance = 5.0 }
capabilities = { img2img = "", sdxl_refine = "" }
lora_kind = "sdxl"                  # fehlt oder "none": nimmt keine LoRAs

[lora."krea2sex_cowgirl.safetensors"]
label = "Cowgirl"; group = "..."; kind = "krea2"; strength = 0.8
min_strength = 0.5; max_strength = 1.0     # optional
trigger_words = ["kreacowgirl"]; sensitive = true
models = ["moody-krea2-mix-v3.modal"]
description = "..."; assistant_notes = "..."; source_name = "..."   # source_name optional
partner_file = "..."                # Video (Wan); wird ignoriert
```

## Parser (`infrastructure/configuration/image_catalog.py`, Klasse `TomlImageCatalogParser`)

Implementiert den application-eigenen Port `ImageCatalogParser.parse(text: str) ->
OperationResult[ImageCatalogData, ImageCatalogError]` (`tomllib`, fail-closed).

- Modell wird importiert, wenn `kind == "t2i"` und `adapter == "modal"`. Sonst
  `SkippedCatalogEntry(MODEL, key, "Art <kind> / Adapter <adapter> wird nicht verwendet")`.
- `prompt_style`: `style.sdxl` gibt `TAGS`; `style.qwen-image` und `style.z-image-turbo` geben `SENTENCES`;
  anderer Wert: Modell übersprungen mit Grund „unbekannter Prompt-Stil <wert>“.
- `lora_kind`: fehlt oder `none` gibt `None`.
- `steps`/`guidance` aus `defaults` (optional); `capabilities` = Schlüssel der Tabelle.
- LoRA wird importiert, wenn `models` mindestens einen **importierten** Modellschlüssel enthält und
  `kind` gesetzt ist; `model_keys` = nur die importierten. Sonst übersprungen mit Grund
  („kein importiertes Bildmodell“). `partner_file`, Video-LoRAs gehören dazu: werden übersprungen.
- Validierung (sonst `ImageCatalogError(INVALID_DOCUMENT, Meldung mit Eintrag)`): Dateiname der LoRA
  passt auf `^[^/\\.][^/\\]*\.safetensors$`; `min <= strength <= max` (mit Standardgrenzen für
  fehlende); Gewichte innerhalb -2..2; `trigger_words` Liste nicht leerer Strings (getrimmt, ohne
  Doppelte, Groß/Klein ignoriert); Felder `label`/`kind` nicht leer; unbekannte Felder in `lora`
  und `template` sind **erlaubt** (die Datei teilt sich mit `image_refiner`), unbekannte
  Top-Level-Tabellen ebenfalls.
- Reihenfolge der Ergebnisse = Reihenfolge der Datei.

## Persistenz

Migration `Backend/src/story_game/infrastructure/persistence/postgres/migrations/` mit der nächsten
freien Nummer (aktuell `012_image_catalog.sql`), Tabellen:
`image_models(model_key PK, name, adapter_name, prompt_style CHECK IN ('tags','sentences'), lora_kind NULL, steps NULL, guidance NULL, capabilities JSONB, updated_at)`,
`image_loras(file PK, label, source_name NULL, lora_group, kind, strength, min_strength NULL, max_strength NULL, trigger_words JSONB, sensitive, description, assistant_notes, updated_at)`,
`image_lora_models(lora_file FK, model_key FK, PK beide)`. Kein Löschen; `ON DELETE` nicht nötig.

`PostgresImageCatalogStore` (`.../postgres/image_catalog_store.py`) implementiert `ImageCatalogReader`
(`list_models`, `list_loras` in stabiler Reihenfolge: Modelle nach `model_key`, LoRAs nach `kind`,
`lora_group`, `label`) und `ImageCatalogWriter.upsert(data, now) -> CatalogUpsertCounts(models_added,
models_updated, loras_added, loras_updated)`. Upsert in **einer** Transaktion (nur der Import selbst ist
atomar, Architektur Regel 5); je LoRA wird die Menge `image_lora_models` durch die der Datei ersetzt.
Einträge, die in der Datei fehlen, bleiben. Datenbankfehler werden zu `ImageCatalogStoreError` und im Use
Case zu `ImageCatalogError(STORE_UNAVAILABLE)`. Der Store wird in die bestehende Postgres-Fassade
(`postgres/__init__.py`) und in die Startreihenfolge in `api/app.py` aufgenommen.

## Operationen (`application/image_catalog/`)

- `ImportImageCatalog.apply(ImportImageCatalogRequest(text: str, editor: str))` ->
  `ImageCatalogImported(models_added, models_updated, loras_added, loras_updated, skipped: tuple[SkippedCatalogEntry, ...])`.
  Ablauf: Parser, Writer. Wiederholen ist sicher (idempotent).
- `ListImageCatalog.apply(ListImageCatalogRequest())` -> `ImageCatalogView(models, loras)`.
- `SkippedCatalogEntry(kind: SkippedEntryKind (MODEL|LORA), key: str, reason: str)`.
- `ImageCatalogOperations` (frozen Dataclass: `import_catalog`, `list`) wird in `ApiDependencies.image_catalog`
  (Feld, Standard `None`) bereitgestellt. API-Endpunkte kommen in `NEW-bild-einstellung`.
- Fehler: `ImageCatalogError(kind: ImageCatalogErrorKind (INVALID_DOCUMENT|STORE_UNAVAILABLE), message: str)`.

## Dateien

Neu: `application/image_catalog/{__init__,models,errors,ports,import_image_catalog,list_image_catalog,operations}.py`,
`infrastructure/configuration/image_catalog.py`, `infrastructure/persistence/postgres/image_catalog_store.py`,
Migration. Geändert: `postgres/__init__.py`, `api/dependencies.py`, `api/app.py` (nur Verdrahtung).

## Nicht anfassen

Szenenbild-Code, bestehende Konfiguration, Prompt-Paket, Frontend.

## Tests (Test zuerst)

Parser mit erfundenen Fixtures (nur neutrale Namen): Normalfall, übersprungene Video-/LLM-/lokale
Modelle, unbekannter Stil, LoRA ohne importiertes Modell, `lora_kind = "none"`, Normalisierung der
Trigger-Wörter, ungültiger Dateiname, Min/Max-Verstoß, kaputtes TOML. Store gegen Postgres (Muster
`tests/persistence`): Upsert neu/aktualisiert, Zuordnung ersetzt, Einträge fehlen in Datei bleiben,
Lesereihenfolge. Operationen mit Test-Doubles der Ports: Erfolg, Parserfehler, Store-Fehler,
Wiederholung. Architekturtest: `image_catalog` importiert weder `api` noch `infrastructure`.

## Dokumentation

`docs/development/interfaces/catalog-application.md` und `catalog-infrastructure.md` (neue Bausteine),
`docs/techdocs/configuration.md` (Dateiformat, nicht eingecheckt), Beispiel-Datei und `.gitignore`
folgen in `NEW-bild-integration`.

## Abbruch / Rückfrage

Stoppen und fragen, wenn eine echte Katalogdatei benötigt würde (nie einchecken, nie in Tests).
