# Katalogeinträge archivieren, wiederherstellen und löschen — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

Spätere Pflege nach Architektur Regel 10 (`aktiv, archiviert, gelöscht`). In
`NEW-bild-steuerung` wird nichts entfernt; ein Import löscht nie.

## Ziel

Bildmodelle und LoRAs lassen sich ablegen, wiederherstellen und endgültig löschen; Genutztes ist
geschützt; Wiederholen ist sicher.

## Entwurf

- Tabellen `image_models` und `image_loras` bekommen `archived_at TIMESTAMPTZ NULL`; archivierte Einträge sind
  aus Auswahl und Planauflösung ausgeschlossen, bleiben aber in der Historie sichtbar.
- Leaves je Art: `ArchiveImageModel`, `RestoreImageModel`, `PurgeImageModel`, `ArchiveImageLora`,
  `RestoreImageLora`, `PurgeImageLora`; Ergebnis je Eintrag `RemovalStatus` (`done`, `in_use`, `not_archived`,
  `not_found`; `protected` entfällt, es gibt keine ausgelieferten Standards). `in_use` gilt, wenn die aktive
  Einstellung das Modell/die LoRA wählt (Archivieren, Löschen) oder ein gespeichertes Bild sie nennt (Löschen).
  Regeln liegen in den Leaves.
- Composite `RemoveImageCatalogEntries` mit typisiertem `RemovalMode` (`ARCHIVE`, `PURGE`) und Umfang, ohne
  Wahl im Composition Root; Ergebnis je Eintrag, keine Gesamttransaktion (Regel 5).
- Persistenz-Ports mit getrennten Fähigkeiten (kein generisches `delete`).
- Admin-API unter `/api/v1/admin/image/catalog/...` und Oberfläche (Archiv, Papierkorb) nach dem Muster der
  Prompt-Optionen (`RemovePromptOptions`, `ArchivePromptOption`).
- Nach dem Löschen eines Modells darf die Einstellung nicht auf ein fehlendes Modell zeigen: `in_use` verhindert das.

## Tests

Je Leaf Erfolg, `in_use`, `not_archived`, `not_found`, Wiederholung; Composite je Modus; API und Store.

## Dokumentation

Kataloge und Techdoc wie in `NEW-bild-integration`.
