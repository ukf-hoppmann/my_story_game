# Frontend: Spieler-Knopf ohne Auswahl und Admin-Seite „Bilder“ — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

## Ziel

Spieler lösen die Bilderzeugung nur noch aus. Admins steuern Bildmodell, LoRAs, Refine und
Negativ-Prompts im Bereich „Bilder“ der Einstellungen und pflegen Zusatz-Prompt,
Einschränkungen und Bildstil je Genre in den vorhandenen Prompt-Einstellungen.

## Spieler (`Frontend-Web/src/routes/Play/SceneArt.tsx`, `sceneImages.ts`, `api/apiSlice.ts`, `api/types.ts`)

- `SceneImageControls` zeigt nur Knopf und Status (wartend, fertig, Fehler). Die Auswahl für Modell,
  Refine und Stärke und deren Zustände (`useState`) entfallen, ebenso die Texte `play.sceneImage.model*`
  und Refine-Texte in den Übersetzungen.
- `useCreateSceneImageMutation` sendet keinen Body. Die Capabilities-Antwort hat nur `enabled` und
  `turn_window` (Typ anpassen); Hinweis „Modellliste nicht ladbar“ entfällt.
- Anzeige der Bildmetadaten (Lightbox/Detail, falls vorhanden) bleibt, darf `prompt_style` und `loras`
  zeigen, ist aber nicht nötig.

## Admin-Bereich „Bilder“ (`Frontend-Web/src/routes/Settings/ImageSettings.tsx`, neuer Tab in `Settings.tsx`)

Der Tab ist nur für Admins sichtbar (Muster: `ModelSettings`, `RequireAdmin`). Daten über neue Endpunkte aus
`apiSlice.ts`: `GET /api/v1/admin/image/catalog`, `POST …/catalog/import`, `GET/PUT …/setting`, `GET …/setting/history`.
Typen in `api/types.ts` spiegeln die Schemas.

1. **Katalog**: Zusammenfassung (Anzahl Modelle/LoRAs) und Dateiauswahl für `.toml`; die Datei wird im
   Browser gelesen und als `{toml}` gesendet; Ergebnis zeigt Zählung und `skipped` mit Gründen. Fehler 422 wird
   als Meldung gezeigt.
2. **Bildmodell**: Auswahlfeld aus `models` (Name, Stil `TAGS`/`SENTENCES` als Hinweis). Wechsel des Modells
   entfernt LoRAs, die nicht mehr kompatibel sind, nach einer Bestätigung.
3. **LoRAs**: Liste der kompatiblen (Art und Modell-Zuordnung wie im Backend), gruppiert nach `group`, mit
   Label, Beschreibung, Trigger-Wörtern, Marker „Sensibel“; auswählbar bis `max_loras` (Anzeige „n von max“);
   je ausgewählter LoRA ein Gewichtsfeld mit Startwert `strength` und Grenzen `min_strength`/`max_strength`
   (sonst 0 bis 2). Reihenfolge änderbar (nach oben/unten). Feld `max_loras` (1 bis 10).
4. **Refine**: Schalter, Modell aus Modellen mit Fähigkeit `sdxl_refine`, Stärke 0.1 bis 0.8.
5. **Negativ-Prompts**: zwei Textfelder (Haupt, Refine). Das Feld ist nur aktiv, wenn das gewählte Modell
   (bzw. Refine-Modell) eine Standard-Guidance über 0 hat; sonst deaktiviert mit Hinweis „Dieses Modell wertet
   keinen Negativ-Prompt aus.“ (Der Text bleibt gespeichert.)
6. **Speichern** (`PUT`), Anzeige der aktiven Version (Autor, Zeit), Verlauf (Liste mit Zeit, Autor,
   Modell, LoRA-Anzahl). 422-Fehler zeigen die Backend-Meldung. Ohne gespeicherte Version zeigt die Seite
   den Hinweis, dass der Fallback aus der Konfiguration gilt.

## Prompt-Einstellungen (`Settings.tsx`)

- `AdminPromptKind` = `"task" | "option" | "directive" | "image_style"`.
- Die Direktiven `image_additions` („Zusatz-Prompt für Bilder“) und `image_restrictions` („Einschränkungen
  für Bilder“) erscheinen in der bestehenden Direktiven-Liste mit Bearbeiten, Zurücksetzen, Verlauf; die
  Aufgabe `scene_image_prompt_tags` in der Aufgaben-Liste.
- Neuer Abschnitt „Bildstil je Genre“: je Genre-Option ein Textfeld (vorhandener Eintrag bearbeiten oder
  neu anlegen über `PUT`), Zurücksetzen/Verlauf wie bei Optionen. Bei einer im UI angelegten Option ohne
  Bildstil ist das Feld leer; Zurücksetzen entfällt dort.
- Übersetzungen (de) in den vorhandenen Übersetzungsdateien; keine harten Texte in Komponenten.

## Nicht anfassen

Backend, Spielerinterface außerhalb der Bildsteuerung, Wizard.

## Tests (Vitest, neben den Komponenten)

Spieler: kein Modell-/Refine-Feld, Knopf sendet ohne Body, Capabilities nur `enabled`/`turn_window`
(`SceneArt.test.tsx`, `Play.test.tsx` anpassen). Admin: Tab nur für Admin; Import (Erfolg, Fehler, skipped);
LoRA-Liste filtert kompatible, Maximum, Gewichtsgrenzen, Moduswechsel entfernt unpassende; Refine-Modellliste;
Speichern und 422-Anzeige; Verlauf. Prompt-Einstellungen: neue Direktiven und Bildstil bearbeiten, Verlauf.

## Dokumentation

`Frontend-Web/README.md` (Einstellungen), Techdoc-Hinweis zur Bedienung im Katalog-Kapitel von
`NEW-bild-integration`.

## Abbruch / Rückfrage

Wenn ein Backend-Feld fehlt, das die Seite braucht: stoppen und `NEW-bild-einstellung` oder
`NEW-bild-erzeugung` ergänzen lassen, nicht im Frontend umgehen.
