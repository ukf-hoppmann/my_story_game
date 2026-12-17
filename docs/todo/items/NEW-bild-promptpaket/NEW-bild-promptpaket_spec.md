# Bildprompt-Paket: Stil-Aufgaben, Zusatz-Prompt, Einschränkungen, Bildstil je Genre — Spec

Gemeinsame Verträge, Reihenfolge und Scopes: Spec der Story `NEW-bild-steuerung`.

Scopes: `prompt-profile` und `llm-integration` (beide lesen vor der Umsetzung); Dateien unter
`Backend/prompts/**`, `application/prompt_management/**`, `application/llm/prompt_selection.py`,
`infrastructure/llm/prompts.py`.

## Ziel

Der Bildprompt-Schreiber bekommt je Modell-Stil die passende Aufgabe und vom Admin steuerbare
Anweisungen. Sie sind ein Teil des Prompt-Pakets, damit sie die vorhandene Verwaltung nutzen
(versioniert, zurücksetzbar, mit Verlauf, im Admin-UI editierbar).

## Inhalt im Paket `story.base` (Version bleibt `1`)

1. **Aufgabe `scene_image_prompt_tags`** (`[[tasks]]`): Schreibt den Bildprompt direkt als kurze,
   durch Kommas getrennte englische Bildbegriffe (Hauptmotiv und Figuren mit prägnantem Aussehen, Ort,
   Licht und Stimmung, Kamerasicht und Stil), ohne Sätze, ohne Einleitung, nur der Prompt. Gleiche
   Sichtbarkeitsregeln wie `scene_image_prompt` (nur der jüngste Zug, frühere nur zur Konsistenz, keine
   Schrift/Namen im Bild). Das Wortlimit hängt die Application als letzten Systemprompt an.
2. **Direktive `image_restrictions`** (`selectable = false`, `tasks = ["scene_image_prompt",
   "scene_image_prompt_tags", "scene_image_prompt_compact"]`): verbindliche Einschränkungen. Startwert
   ist der **leere Text** (`text = ""`): ohne Eintrag des Admins gibt es keine Einschränkung. Der Admin
   füllt sie im UI (z. B. „Zeige nur Personen über 30.“).
3. **Direktive `image_additions`** (gleiche Aufgaben): Zusatz-Prompt für jedes Bild. Startwert ebenfalls
   der **leere Text**; der Admin füllt ihn im UI (z. B. „Integriere einen Labrador.“).
4. **Eintragstyp `image_style`** an Optionen: im TOML als optionales Feld `image_style = "…"` einer
   `[[categories.options]]`; Schlüssel des Eintrags `<category>/<option>`. Gelesen wird nur
   `genre/<option>`. Startwerte der Bildstile (kurz, deutsch, ein bis zwei Sätze) für `dark_fantasy`
   (düster, entsättigt, Nebel, Verfall, schwere Schatten), `fantasy` (leuchtend, märchenhaft,
   weiches Licht, reiche Farben), `science_fiction` (kühles Licht, technische Oberflächen,
   Neon und Chrom), `steam_punk` (Messing, Dampf, warmes Gaslicht, Zahnräder).

## Persistenz und Verwaltung

- **Leere Direktiven.** Heute lehnen `PromptEntry` (`application/prompt_management/models.py`, Text darf
  nicht leer sein), die Prüfung `entry_text <> ''` in `system_prompts` (Migration `007`), das Schema
  `UpdatePromptTextRequestModel`/`PromptVersionModel` (`min_length=1`) und der Loader leere Texte ab. Neu
  darf der Text einer **Direktive** leer sein („keine Wirkung“); Aufgaben, Optionen und `image_style`
  bleiben nicht leer. Umsetzung: `PromptEntry` prüft nur für Nicht-Direktiven; Migration ersetzt die Prüfung
  durch `entry_kind = 'directive' OR btrim(entry_text) <> ''` (Namen der bestehenden Prüfung im Schema
  nachsehen); Schemas erlauben leeren Text bei `kind = directive`; der Loader akzeptiert `text = ""` bei
  `[[directives]]`; `directives_for` und die Resolver lassen leere Direktiven aus. Folge: auch die
  bestehenden Story-Direktiven lassen sich im UI leeren (und so abschalten); das ist gewollt und im Test und
  in der Doku festgehalten.
- `PromptEntryKind` bekommt `IMAGE_STYLE = "image_style"`. Migration (nächste freie Nummer) erweitert die
  Prüfung `entry_kind IN ('task','option','directive')` in `system_prompts` um `'image_style'`; die Prüfung
  `entry_text <> ''` bleibt, ein fehlender Stil ist ein **fehlender Eintrag**, kein leerer.
- Seed (`toml_seed`): `image_style`-Einträge werden wie Optionen geseedet; Reset stellt den Originaltext
  her (`toml_reset`). Für einen Eintrag ohne Original (Bildstil einer im UI angelegten Option) ist Reset
  nicht anwendbar (typischer Fehler wie bei anderen Einträgen ohne Original).
- `PUT` des Textes (`UpdatePromptText`): für `image_style` mit bekanntem Optionsschlüssel wird ein
  fehlender Eintrag mit Quelle `ui` angelegt; für Schlüssel ohne vorhandene Option ist es ein Fehler.
  Admin-API und Schema (`api/schemas/admin_prompts.py`, `PromptEntryKind`) kennen den neuen Wert;
  die Liste der Einträge enthält `image_style`-Einträge (Position nach den Optionen).
- Lebenszyklus (Architektur Regel 10): Archivieren einer Option lässt ihren `image_style`
  unverändert; Wiederherstellen setzt alles zurück; **Löschen** (`PurgePromptOption`) entfernt auch die
  Versionen des `image_style` derselben Option (in derselben Entfernung, Ergebnis je Option bleibt
  `done`). Blockier-Regeln ändern sich nicht.
- Loader (`infrastructure/llm/prompts.py`): erlaubte Option-Felder `{"id","description","image_style"}`;
  `image_style` nicht leer, wenn vorhanden; fail-closed wie bisher (unbekannte Felder, Duplikate,
  Direktiven für unbekannte Aufgaben). `PromptOption` bekommt `image_style: str | None = None`.
  `DbPromptPackageCatalog` baut das Paket aus den gespeicherten aktiven Einträgen inkl. `image_style`.

## Application (`application/llm/prompt_selection.py`, `application/scene_image/prompt_sections.py`)

```python
class SceneImagePromptSelection:   # frozen
    task: PromptTask
    restrictions: str | None       # Text der Direktive image_restrictions
    additions: str | None          # Text der Direktive image_additions

STYLE_TASK_IDS = {PromptStyle.SENTENCES: "scene_image_prompt", PromptStyle.TAGS: "scene_image_prompt_tags"}

class SceneImagePromptResolver:    resolve(package_id, version, style: PromptStyle) -> SceneImagePromptSelection
class CompactImagePromptResolver:  resolve(package_id, version) -> SceneImagePromptSelection
class SceneImageGenreStyleResolver: resolve(package_id, version, genre_option_id: str) -> str | None

def compose_system_prompts(selection, genre_style: str | None, *, max_words: int | None = None) -> tuple[str, ...]
```

`PromptStyle` liegt in `application/image_catalog/models.py`; `prompt_selection` importiert es von dort
(Application importiert Application). `compose_system_prompts` liefert in fester Reihenfolge:
Aufgabentext; mit Etikett „Verbindliche Einschränkungen …“ den Text der Einschränkungen; mit Etikett
„Zusätzliche Wünsche …“ den Zusatz-Prompt; mit Etikett „Bildstil des Genres:“ den Genre-Stil; zuletzt
(nur wenn `max_words` gesetzt) „Höchstens {n} Wörter.“. Fehlende Teile entfallen. Die Etiketten sind
Konstanten (Wortlaut siehe Story-Spec). `CompactImagePromptRequest.system_prompts` und
`SceneImagePromptRequest.system_prompts` nehmen das Ergebnis; die Request-Typen bleiben unverändert
(sie validieren schon „mindestens ein Systemprompt“).

Die alten Resolver-Rückgabewerte (`PromptTask`) werden ersetzt; Aufrufer (`generate_scene_image`) werden
in `NEW-bild-erzeugung` angepasst. Bis dahin bleibt der Aufruf kompatibel: in diesem Task nutzt
`GenerateSceneImage` `selection.task` (Verhalten unverändert, `style = SENTENCES`).

## Nicht anfassen

Story-Aufgaben, Optionstexte, Katalog, Frontend, Szenenbild-Ablauf (außer der Anpassung am Resolver-Aufruf).

## Tests (Test zuerst)

Loader: neue Aufgabe/Direktiven/`image_style` ladbar; leerer Direktiventext erlaubt, leerer Aufgaben-,
Options- und Bildstiltext sowie unbekanntes Option-Feld abgelehnt. Leere Direktive: Seed, Edit auf leer und
Reset funktionieren; Resolver liefert `None`, `compose_system_prompts` lässt sie aus. Seed und Reset für `image_style`. Admin-API: Liste enthält `image_style`, PUT legt für eine
vorhandene Option an, Fehler für unbekannte Option, Verlauf. Lebenszyklus: Archivieren behält, Löschen
entfernt den Stil. Resolver: Aufgabe je Stil, Direktiven, Genre-Stil vorhanden/fehlend.
`compose_system_prompts`: Reihenfolge, Auslassen, Limit. Persistenztest für die erweiterte Prüfung.

## Dokumentation

`docs/development/architecture/prompt-profile.md` (Regel 5 um `image_style` ergänzen),
`docs/development/interfaces/llm-integration.md`, `catalog-application.md`, Techdoc zu Prompts/Szenenbildern.

## Abbruch / Rückfrage

Stoppen und fragen, wenn die Architekturregel 5 des Scopes `prompt-profile` (fail-closed) durch den
neuen Eintragstyp berührt wird; dann Konflikt nach Skill `harness-conflicts` melden.
