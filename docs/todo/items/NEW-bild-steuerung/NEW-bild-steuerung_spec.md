# Bildmodell, LoRAs und Bildprompt vom Admin steuern — Spec

Dieses Dokument ist die gemeinsame Grundlage der Tasks `NEW-bild-*`. Die Verträge
unten sind festgelegt; die Task-Specs verweisen darauf und dürfen sie nicht
abwandeln. Alle Tasks sind so geschnitten, dass sie hintereinander in einer
Umsetzung fertiggestellt werden können (Reihenfolge und Abhängigkeiten siehe
unten).

## Ziel und Abgrenzung

Heute wählt jeder Spieler im Play-Screen Bildmodell, Refine und Stärke, die
Modellliste kommt zur Laufzeit von Modal (`GET {control_url}/models`), und der
Ablauf in `GenerateSceneImage` ist an den Refine-Schalter gekoppelt. Neu legt der
Admin alles fest; der Spieler löst nur noch die Erzeugung aus. Modelle
unterscheiden sich in **Daten** (`prompt_style`, `lora_kind`, Vorgaben), nicht in
Code-Pfaden; der Ablauf ist für alle Modelle derselbe Composite.

Nicht Teil: LLM-Auswahl der LoRAs (Task `NEW-bild-lora-llm`), Löschen von
Katalogeinträgen (Task `NEW-bild-lebenszyklus`), Video- und LLM-Modelle, Auto-Erzeugung
(`TASK-039`), WorldState im Bildprompt (`TASK-038`). `TASK-040` (Bildprompt-Stil je
Modellprofil) wurde abgelehnt, weil diese Story ihn abdeckt.

## Reihenfolge

1. `NEW-bild-umbau` (A) — unabhängig, zuerst (reiner Umbau).
2. `NEW-bild-katalog` (B) — unabhängig.
3. `NEW-bild-promptpaket` (D) — braucht A.
4. `NEW-bild-einstellung` (C) — braucht B.
5. `NEW-bild-erzeugung` (E) — braucht A, B, C, D.
6. `NEW-bild-frontend` (F) — braucht C, D, E.
7. `NEW-bild-integration` (G) — braucht E, F.
Optional später: `NEW-bild-lebenszyklus` (H), `NEW-bild-lora-llm` (I).

## Struktur (Vokabular nach `docs/development/interfaces/application-composition.md`)

```text
Composition Root (api/app.py) -> Composition Builder _compose_scene_images
  RequestSceneImage (Leaf)               loest ImageGenerationPlan auf, speichert ihn am Bild
  GenerateSceneImage (Top-Level Composite)   Reihenfolge, fuer alle Modelle gleich
    ComposeImagePrompt (Composite Level 1)
      WriteImagePrompt (Leaf)            Aufgabe nach PromptStyle, Anweisungen, Trigger-Woerter
      CompactImagePrompt (Leaf)          nur bei Refine und Stil SENTENCES
    RenderImage (Leaf)                   SceneImageRenderer-Port (Modal-Adapter), inkl. Refine-Stufe
    Writer-Port                          Prompts speichern, Bild abschliessen oder Fehler speichern
```

Austausch erfolgt an Ports und Daten, nicht über Fabriken pro Modell: neuer Stil =
neuer `PromptStyle`-Wert plus Aufgabe im Prompt-Paket; neuer Anbieter = anderer
`SceneImageRenderer`-Adapter; neue LoRA-Quelle = anderer Parser. Der
Composition Builder verdrahtet nur Leaves und entscheidet weder Modus noch
Reihenfolge (Architektur Regel 4).

## Verträge

Neues Paket `Backend/src/story_game/application/image_catalog/` (kein Import von API
oder Infrastruktur). Alle Werte `@dataclass(frozen=True, slots=True)`.

```python
class PromptStyle(StrEnum):
    TAGS = "tags"            # kurze, kommagetrennte Bildbegriffe (SDXL)
    SENTENCES = "sentences"  # ausfuehrliche Saetze (Qwen, Krea 2, Z-Image, MiniMax)

DEFAULT_MIN_WEIGHT = 0.0; DEFAULT_MAX_WEIGHT = 2.0   # Modal erlaubt -2..2
DEFAULT_MAX_LORAS = 6; MAX_LORAS_LIMIT = 10
MIN_REFINE_STRENGTH = 0.1; MAX_REFINE_STRENGTH = 0.8; DEFAULT_REFINE_STRENGTH = 0.35

class ImageModelEntry:
    key: str                  # TOML-Schluessel, z. B. "juggernaut-xl-ragnarok.modal"
    name: str
    adapter_name: str         # Modellname beim Anbieter = Feld `model` der Modal-Anfrage
    prompt_style: PromptStyle
    lora_kind: str | None     # None, wenn das Modell keine LoRAs nimmt ("none" oder fehlend)
    steps: int | None
    guidance: float | None
    capabilities: tuple[str, ...]   # Schluessel der TOML-`capabilities`, z. B. "sdxl_refine"

class ImageLoraEntry:
    file: str                 # Dateiname, Schluessel; ^[^/\\.][^/\\]*\.safetensors$
    label: str
    group: str                # "" wenn keine
    kind: str                 # LoRA-Art, gleich ImageModelEntry.lora_kind
    strength: float           # Startgewicht
    min_strength: float | None    # None = DEFAULT_MIN_WEIGHT
    max_strength: float | None    # None = DEFAULT_MAX_WEIGHT
    trigger_words: tuple[str, ...]
    sensitive: bool
    model_keys: tuple[str, ...]   # Modelle (nur importierte Bildmodelle), fuer die sie gilt
    description: str          # fuer Menschen; "" wenn leer
    assistant_notes: str      # Hinweise fuer die spaetere LLM-Auswahl; "" wenn leer
    source_name: str | None

class SelectedLora:  file: str; weight: float

class ImageGenerationSetting:
    model_key: str
    loras: tuple[SelectedLora, ...] = ()
    max_loras: int = DEFAULT_MAX_LORAS
    refine_enabled: bool = False
    refine_model_key: str | None = None
    refine_strength: float = DEFAULT_REFINE_STRENGTH
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None

class ImageGenerationSettingVersion:
    version_id: StableId; setting: ImageGenerationSetting
    created_at: datetime; created_by: str | None; is_active: bool
```

Kataloggrenzen: `min_strength <= strength <= max_strength` (mit den Standardgrenzen,
wenn None). Ein Modell ist Refine-Modell, wenn `"sdxl_refine"` in `capabilities`
steht. Die Zuordnung LoRA zu Modell gilt, wenn `lora.kind == model.lora_kind` **und**
`model.key in lora.model_keys`.

Der Plan, den `RequestSceneImage` auflöst und am Bild speichert
(`application/scene_image/models.py`, ersetzt `ResolvedSceneImageOptions`):

```python
class PlannedLora:  file: str; weight: float; trigger_words: tuple[str, ...]
class PlannedRefine: model: str (adapter_name); strength: float; negative_prompt: str | None
class ImageGenerationPlan:
    model: str | None; prompt_style: PromptStyle
    loras: tuple[PlannedLora, ...]; negative_prompt: str | None
    refine: PlannedRefine | None
    width: int; height: int; seed: int
```

Fallback ohne Admin-Einstellung (kein Fehler, App läuft wie vor der Story): Modell =
`SceneImageDefaults.model`, Stil SENTENCES, keine LoRAs, Refine aus
`SceneImageDefaults` (`refine`, `refine_model`, `refine_strength`), Negativ-Prompts aus
`SceneImageDefaults`.

Prompt-Paket (`Backend/prompts/story.base/1.toml`, Version bleibt `1`): Aufgaben
`scene_image_prompt` (SENTENCES), `scene_image_prompt_tags` (TAGS),
`scene_image_prompt_compact` (Kürzung für Refine); Direktiven `image_restrictions` und
`image_additions` (`selectable = false`, gelten für alle drei Aufgaben); Eintragstyp
`image_style` mit Schlüssel `<category>/<option>`, gelesen wird nur `genre/<option>`.
Reihenfolge der Systemprompts für den Bildprompt-Schreiber, fest:
Aufgabentext, Einschränkungen, Zusatz-Prompt, Genre-Bildstil, (nur TAGS) Wortlimit.
Feste Etiketten (Konstanten in `application/scene_image/prompt_sections.py`):
`Verbindliche Einschränkungen für das Bild (haben Vorrang vor allem anderen):`,
`Zusätzliche Wünsche für jedes Bild (soweit sie zur Szene passen):`,
`Bildstil des Genres:`, `Höchstens {n} Wörter.`

HTTP-API (alle `require_admin`, Präfix `/api/v1/admin/image`):
`GET /catalog`, `POST /catalog/import` (Body `{"toml": str}`, höchstens 1 MiB),
`GET /setting`, `PUT /setting`, `GET /setting/history`.
Spieler-API: `POST /api/v1/runs/{run_id}/scene-images` ohne Body;
`GET /api/v1/scene-images/capabilities` liefert nur `enabled` und `turn_window`.

Modal-Wire (aus dem Projekt `image_refiner`, `generator/server.py`): `loras` ist eine
Liste `{"file": "<Dateiname>.safetensors", "weight": <float, -2..2>}` im Body von
`POST {url}/generate`; Modal wendet LoRAs nur auf Modelle derselben Art an.

## Dateien und Datenschutz

Die Katalogdatei (`image-catalog.local.toml`) ist lokal, wird nie eingecheckt und per
Upload im Admin importiert; sie enthält Modelle (`[template."<key>"]`) und LoRAs
(`[lora."<datei>.safetensors"]`) und wird auch von `image_refiner` gelesen. Im Repo liegt nur
eine Beispieldatei mit erfundenen Einträgen. Tests nutzen erfundene Fixtures.

## Architektur und Scopes

- Root-Regeln 1 bis 6, 9; Scope `llm-integration` (Prompt-Anweisungen gehören der
  Application, der Adapter rendert nur), Scope `persistence`, Scope `prompt-profile`
  (Task `NEW-bild-promptpaket`). Regel 10 (Lebenszyklus): in dieser Story wird nichts
  gelöscht; das Entfernen von Katalogeinträgen ist Task `NEW-bild-lebenszyklus`.
- Geheimnisse bleiben in `scene_image.secrets.toml`; der Katalog enthält keine.

## Tests

Pro Task nach Skill `harness-testing`; Muster: `tests/application/test_model_settings.py`,
`tests/api/test_admin_models.py`, `tests/api/test_scene_images_api.py`, Persistenztests
unter `tests/persistence/`, Frontend-Vitest neben den Komponenten. Test zuerst bei neuem
Verhalten mit klarer Schnittstelle; keine neuen Tests beim reinen Umbau (A).
