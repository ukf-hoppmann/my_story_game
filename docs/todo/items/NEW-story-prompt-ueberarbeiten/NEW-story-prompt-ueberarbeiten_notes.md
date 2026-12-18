# NEW-story-prompt-ueberarbeiten — Story-Prompt überarbeiten

## State

- Goal/Status: Sammelbecken für Mängel am Story-Prompt; erste Analyse (Weltwissen) erfasst, noch nichts umgesetzt (2026-12-18).
- Next step: Mit dem Owner entscheiden, welche Punkte zuerst umgesetzt werden; Vorschlag Punkte 1–3 (2026-12-18).
- Open:
  - Welche Punkte zuerst umgesetzt werden (2026-12-18)
  - Wie die Welt-Prämisse (Punkt 4) gespeichert wird; berührt `GameConfiguration`, Persistenz und Architektur (2026-12-18)
  - Verhältnis zu `TASK-018` (verdecktes Wissen kennzeichnen) und `TASK-049` (Wissen/Sichtbarkeit befüllen): Punkt 2 überschneidet sich (2026-12-18)
- Decided:
  - Dieses Item sammelt weitere Auffälligkeiten am Story-Prompt (2026-12-18)
- References: TASK-018, TASK-049; Code `application/generate_story.py`, `application/story_prompt_sections.py`, `application/select_always_included.py`, `application/apply_selection_budget.py`, `infrastructure/llm/openai_compatible/story_generation_wire.py`, `Backend/prompts/story.base/1.toml`

State confirmed after entry 2026-12-18 — Analyse: Welches Wissen geht in den Story-Prompt (6cb887fbdef6)

## 2026-12-18 — Analyse: Welches Wissen geht in den Story-Prompt

### Discussed

Aufbau des Prompts für den nächsten Story-Text:

- System-Nachricht: Task-Text `story_generation` und Direktiven (`npc_agency`, `narrative_boundaries`, `genre_plot_variation`) aus `story.base/1.toml`.
- User-Nachricht mit vier Blöcken: `[configuration]` (Sprache, Optionen, Grenzen), `[world_state]` (scene, entities, relations, facts, knowledge, rules, goals), `[story_state]` (letzte 3 Zusammenfassungs-Segmente, letzte 2 Züge), `[user_prompt]` (aktuelle Eingabe).
- Der Weltausschnitt ist begrenzt (max. 15 Entitäten, 20 Fakten, 10 Ziele). Quellen: gesteuerte Figur, Szenen-Orte samt Figuren, Namen in Eingabe und letzter Erzählung, direkte Nachbarn. Regeln und offene Haupt-Ziele kommen immer mit.

Auslöser: Die AI hat beim Denken vermutet, wer der Spieler ist, obwohl es Weltwissen ist.

Befunde (Lücken):

1. Spielerfigur nicht benannt: `controlled_entities` wird befüllt, aber nie gerendert. Die Figur steht nur als normale Zeile in `[entities]`, und „Rolle: player“ nur, wenn sie ein `actor`-Objekt hat. Nirgends steht, dass `[user_prompt]` die Handlung dieser Figur ist.
2. Sichtbarkeit fehlt: `Visibility` wird bewusst nicht gerendert, verborgene und bekannte Fakten sind im Prompt nicht zu unterscheiden (Überschneidung mit `TASK-018`).
3. `[knowledge]` ist inhaltsleer: „X weiß seit Zug N von einer der genannten Tatsachen“, ohne die Tatsache.
4. Keine Welt-Prämisse: `GameConfiguration` hat nur Sprache, Profil-Optionen, Grenzen und Paket-Referenz; kein Setting-/Ausgangslage-Text.
5. Kurzes Gedächtnis (2 Züge, 3 Segmente) und grobes Kürzen: Fakten und Ziele über dem Limit werden in Listenreihenfolge gekappt, ohne Rangfolge.

Vorschlag (noch nicht umgesetzt): (1) Block `[player_character]` mit Name, Beschreibung, Zustand, Wissen und Zeile im Task-Text, dass `[user_prompt]` die Handlung dieser Figur ist; (2) Fakten nach Sichtbarkeit trennen; (3) Wissenseinträge mit Fakt-Text rendern; (4) Welt-Prämisse einführen; (5) Budget und Rangfolge prüfen.

### Decided

- Es wird dieses Sammel-Item angelegt; weitere Auffälligkeiten am Story-Prompt kommen hier hinein.

### Open

- Welche Punkte zuerst umgesetzt werden.
- Wie die Welt-Prämisse gespeichert wird.
- Abgrenzung zu `TASK-018` und `TASK-049`.
