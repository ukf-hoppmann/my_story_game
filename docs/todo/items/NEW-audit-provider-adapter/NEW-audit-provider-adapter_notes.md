# NEW-audit-provider-adapter — Provider-Adapter zu einem Satz für alle Anbieter zusammenlegen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Plan vorlegen und Freigabe einholen. (2026-12-26)
- Open: nichts
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture/llm-integration.md` §4; `infrastructure/llm/openai_compatible/scene_image_adapters.py` (Vorbild)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (bd342bf7a754)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- LM Studio, Groq und Gemini haben je fünf Adapter unter `Backend/src/story_game/infrastructure/llm/<anbieter>/`. Nach Ersetzen des Anbieternamens sind alle 15 Dateien paarweise gleich (0 Zeilen Unterschied).
- Zwei der drei Sätze sind überflüssig: 614 Zeilen Code. Die Adaptertests von Groq und Gemini (1148 Zeilen) sind bis auf zwei zusätzliche LM-Studio-Tests in `test_adapter.py` ebenfalls Kopien.
- `api/app.py` nennt für jede Aufgabe alle drei Klassen einzeln. Ein vierter Anbieter bräuchte fünf neue Klassen und Einträge an fünf Stellen.
- **Vorschlag:** wie `scene_image_adapters.py` eine Klasse je Aufgabe mit `provider_id` und `provider_label`. `settings.py` je Anbieter und die `Routing*Adapter` bleiben.
- **Zu beachten:** Das Vorbild protokolliert ungültige Antworten nicht, die 15 Adapter schon (`log_invalid_response`). Der gemeinsame Ablauf muss das übernehmen; die Bild-Adapter können es dabei mitbekommen.
- **Regel:** `llm-integration` §4 verlangt, dass ein Adapter zu einer Anbieter-Modell-Kombination übersetzt. Jede gebaute Instanz ist an genau einen Anbieter gebunden, wie heute bei den Bild-Adaptern.
- Betroffen sind auch die Tests `test_live.py`, `human_test_support.py`, `test_story_initialization_live.py` und drei Log-Tests unter `Backend/tests/api/`, die die alten Klassen importieren.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.
