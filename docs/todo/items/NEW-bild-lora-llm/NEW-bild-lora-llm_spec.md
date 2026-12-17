# LoRA-Auswahl durch eine LLM — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

Erweiterung nach `NEW-bild-erzeugung`. Der Rahmen ist dort schon vorbereitet: Katalogfeld
`assistant_notes`, Plan mit `loras`, `max_loras`, Sensibel-Marker.

## Ziel

Die LLM wählt aus den kompatiblen, aktiven LoRAs (Label, Kurzbeschreibung `description`, Hinweise
`assistant_notes`, Trigger-Wörter) die zur Szene passenden, höchstens `max_loras`; die Auswahl wird
gegen den Katalog geprüft, bevor gerendert wird.

## Entwurf

- Port `ImageLoraSelector` (anwendungseigen): `select(request: LoraSelectionRequest) ->
  OperationResult[tuple[SelectedLora, ...], LoraSelectionError]`; Request enthält die Szenenbeschreibung
  (den Bildprompt oder die Zugfenster), das Modell und die **bereits gefilterten** Kandidaten, `max_loras`
  und ob Sensibles erlaubt ist.
- Implementierungen: `AdminConfiguredLoraSelector` (liefert die Auswahl der Einstellung, bisheriges
  Verhalten) und `LlmLoraSelector` (strukturierter Output; Prompt als neue Aufgabe `image_lora_selection` im
  Prompt-Paket; eigenes Modell über die Modelleinstellungen `admin_models`).
- Einstellung bekommt `lora_mode` (`FIXED` | `LLM`) und für `LLM` optional fest gesetzte Pflicht-LoRAs; die
  Planauflösung ruft den Selector als Leaf in `ComposeImagePrompt` **vor** dem Schreiben des Prompts auf
  (die Trigger-Wörter der gewählten LoRAs gehören in den Prompt).
- Validierung der LLM-Ausgabe mit `validate_image_generation_setting`-Regeln (Art, Zuordnung, Gewicht,
  Anzahl); unbekannte Namen werden verworfen; Fehler oder leere Ausgabe fällt auf `FIXED` zurück.
- Vorlage zur Orientierung: Projekt `image_refiner` (`src/refiner/modules/models/lora_assistant.py`,
  `src/refiner/modules/series/loras.py`: Kandidaten je Modell, Sensibel nur mit Freigabe, Höchstzahl).

## Tests

Auswahl, ungültige Ausgabe, Fallback, Sensibel-Freigabe, Begrenzung; Sequenz im Composite.
