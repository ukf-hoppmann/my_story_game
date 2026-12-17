# Bildsteuerung: Integrationstest, Doku und Betrieb — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

## Ziel

Die Story ist ein Ganzes: Der Ablauf funktioniert vom Katalogimport bis zum Modal-Aufruf, die
Dokumentation stimmt, und die lokale Katalogdatei bleibt aus Git heraus.

## Integrationstest (`Backend/tests/api/test_scene_images_integration.py` erweitern oder neue Datei daneben)

Mit Fakes (Prompt-Schreiber, Renderer-Double, In-Memory-Ports oder Test-Postgres wie vorhandene
Integrationstests): Admin importiert einen erfundenen Katalog, speichert eine Einstellung (Modell
`SENTENCES` mit zwei LoRAs, Refine aus), ein Spieler-POST startet ein Bild; geprüft werden gespeicherter
Plan, Systemprompts (Einschränkungen, Zusatz-Prompt, Genre-Stil), Trigger-Wörter im Prompt und der
Renderer-Aufruf mit `loras`. Zweiter Lauf mit `TAGS` und Refine: ein Prompt-Aufruf, Refine-Prompt ohne
Trigger-Wörter, Refine-Modell des Katalogs. Dritter Lauf ohne Einstellung: Fallback.
Negativ-Prompt: nur bei Modell mit Guidance über 0 im Renderer-Aufruf.
Fehlerpfade: Katalog fehlt/unpassend nach Änderung (`CONFIGURATION`), Renderer-Fehler wird am Bild
gespeichert, Nicht-Admin bekommt 403 auf den Admin-Endpunkten.

## Dateien und Betrieb

- `.gitignore`: Zeile `*.local.toml` (die echte Katalogdatei heißt `image-catalog.local.toml`).
- `Backend/configs/image-catalog.example.toml`: neutrale, **erfundene** Beispieleinträge (zwei Modelle mit
  Stilen `style.sdxl` und `style.qwen-image`, eine Refine-fähige SDXL-Vorlage, zwei LoRAs mit Grenzen und
  Trigger-Wörtern), kommentiert; Test, dass sie vom Parser gelesen wird.
- Techdocs: `docs/techdocs/operations/szenenbilder.md` (Katalog importieren, Einstellung, Stile, Anweisungen,
  Refine, Fallback), `docs/techdocs/configuration.md` (`[scene_image]` jetzt Fallback; Katalogformat),
  `docs/techdocs/interfaces.md` (Endpunkte), `docs/techdocs/architecture.md` (Bildmodul als Composite).
- Interface-Kataloge unter `docs/development/interfaces/` (`catalog-application.md`, `catalog-api.md`,
  `catalog-infrastructure.md`, `catalog-frontend.md`, `http-api.md`, `llm-integration.md`) nach Skill
  `harness-interfaces`.
- Tagesbericht nach Skill `harness-daily`; Versionierung nach Skill `harness-semver` beim Zusammenführen
  (Funktion mit API-Änderung).
- `TASK-041` (Livetest gegen Modal) ist bereits an die neue Steuerung angepasst (Freigabe des Owners 2026-12-17).
  Nach der Umsetzung dieser Story wird er ausgeführt; das kostet Geld und braucht die ausdrückliche Freigabe
  des Owners.

## Nicht anfassen

Fachlogik der anderen Tasks; kein echter Modal-Aufruf, keine echten Katalogdaten.

## Abbruch / Rückfrage

Stoppen, wenn ein Test gegen die echte Katalogdatei nötig scheint; die Datei bleibt beim Owner.
