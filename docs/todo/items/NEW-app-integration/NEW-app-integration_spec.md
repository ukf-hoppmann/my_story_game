# NEW-app-integration — App ausliefern und alte Hülle ablösen (Spec)

## Reihenfolge

Auf Wunsch des Owners (2027-01-02) vorgezogen, vor `NEW-app-spielen`: der Starter
baut die neue App, die alte Hülle samt `assetlinks.json` ist entfernt, die Doku dazu
stimmt. Am Ende bleiben: Anleitung für Bekannte und Prüfliste für die ganze App,
Gesamtprüfung, und nach der Abnahme durch den Owner `apk/PLAN.md` und `apk/design/`
entfernen.

## Umfang

- `./story-starter apk`: baut die neue App (Node prüfen, `npm ci`, Web-Build,
  `cap sync`, Gradle). `--host` ist jetzt die Domain des **Backends**; Meldungen,
  Hilfe und die Prüfung von Java, SDK und Node stimmen. Befehl, Optionen und
  Umgebungsvariablen für die Signatur bleiben.
- Alte Hülle entfernen: `apk/app/`, ihre Gradle-Dateien, `assetlinks.json` samt
  Verweisen. Manifest und Symbole der Website bleiben (`STORY-029`).
- Komponente `apk` in `docs/VERSION` und `.claude-harness/config.toml` zeigt auf die
  neuen Dateien (`sync`, `paths`); die Version steht nur an einer gepflegten Stelle.
- Techdocs: `operations/android-app.md`, `operations/story-starter.md`,
  `architecture.md`, `configuration.md`, `README.md`, `apk/README.md`. Anleitung für
  Bekannte und Prüfliste neu, mit Fingerabdruck und Update von der alten Hülle.
  `apk/PLAN.md` und `apk/design/` entfernen, wenn nichts mehr darauf verweist.
- Gesamtprüfung gegen alle Kriterien der Story; gleiche Bausteine der App
  zusammenführen, Ungenutztes entfernen.
- Größe der APK unter 15 MB; keine Domain in Repository oder Logs.

## Prüfung

Update über die alte Hülle mit demselben Schlüssel; `apksigner verify`; Prüfliste
auf einem Gerät des Owners. Die signierte APK baut der Owner selbst mit dem
Starter, weil der Schlüssel bei ihm liegt.
