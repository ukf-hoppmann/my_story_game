# Interface: LLM integration

## Purpose

The application owns every model-facing contract: ports, request and result types, and the provider-independent error. Infrastructure adapters implement the ports; no provider type crosses the boundary. Application code lives in `Backend/src/story_game/application/llm/`, adapters and configuration loading in `Backend/src/story_game/infrastructure/llm/` and `Backend/src/story_game/infrastructure/configuration/`, and the wiring in `Backend/src/story_game/api/app.py`.

## Use

### Ports

All ports are `Protocol`s in `Backend/src/story_game/application/llm/ports.py`. Each method takes one `LLMGenerationCall[Request]` (`model_selection`, `generation_options`, `request`) and returns `OperationResult[Success, LLMError]`; callers never see exceptions for expected model failures.

| Port (method) | Request | Success type | Defined in |
|---|---|---|---|
| `StoryGenerationPort.generate` | `StoryGenerationRequest` (`system_prompts`, `configuration`, `world_state`, `story_state`, `user_prompt`) | `StoryGenerationData` (`text`, `continuation_options`, MAY be empty) | `Backend/src/story_game/application/llm/contracts.py` |
| `StoryInitializationPort.generate` | `StoryInitializationRequest` (`system_prompts`, `configuration`, `initial_prompt`, `controllable_characters`) | `InitialStoryText` (`text`, `continuation_options`, MAY be empty) | `Backend/src/story_game/application/llm/contracts.py` |
| `InitialWorldExtractionPort.extract` | `InitialWorldExtractionRequest` (`system_prompts`, `opening_narration`, `language`, `perspective`, `control_mode`) | `WorldInitializationCandidate` | `Backend/src/story_game/application/llm/initial_extraction.py` |
| `TurnExtractionPort.extract` | `TurnExtractionRequest` (`system_prompts`, `narration`, `world_state`, `language`, `with_evidence`) | `TurnChangeCandidate` | `Backend/src/story_game/application/llm/turn_extraction.py` |
| `StorySummaryPort.summarize` | `StorySummaryRequest` (`system_prompts`, `turns` as `SummarizedTurn`, `language`) | `StorySummaryText` | `Backend/src/story_game/application/llm/summary.py` |
| `SceneImagePromptPort.write` | `SceneImagePromptRequest` (`system_prompts`, `turns`, `language`, `world`: `SceneImageWorldContext` with the scene location and the cast's appearance, conditions and items; supplementary, the turn texts win) | `SceneImagePromptText` | `Backend/src/story_game/application/llm/scene_image_prompt.py` |
| `CompactImagePromptPort.compact` | `CompactImagePromptRequest` (`system_prompts`, `prompt`, `max_words`) | `SceneImagePromptText` | `Backend/src/story_game/application/llm/scene_image_prompt.py` |

Request and result types are frozen dataclasses that normalize and validate in `__post_init__` (stripped text, at least one system prompt, no empty results). Further ports in the same module: `GenerationConfigurationResolver.resolve(task)` returns the model and options for a `GenerationTask` (`story`, `extraction`, `summary`, `scene_image`); `PromptPackageCatalog.load(package_id, version)` returns a `PromptPackage`; `ModelSelectionResolver.resolve(logical_model_id)` returns a `ModelSelection` (`provider_id`, `model_id`). `GenerationOptions` carries `temperature` and `max_output_tokens`.

### Initial extraction schema

`WorldInitializationCandidate` (`entities`, `links`, `facts`, `scene_refs`, `suggested_title`) is the model's untrusted proposal for the first world state:

- `CandidateEntity`: `local_ref`, `kind`, `label`, `description`, `conditions` (`CandidateCondition` with `name` and `lifetime`, `momentary` or `permanent`; default `permanent`), `aliases`, optional `evidence`, optional `same_as` (turn extraction only; the initial extraction never sets it).
- `CandidateLink`: `source_ref`, `target_ref`, `kind`, `quantity` (positive or none), `description`, optional `evidence`.
- `CandidateFact`: `statement`, optional `subject_ref`, optional `evidence`, `lifetime` (`CandidateLifetime`: `momentary`, `scene`, `permanent`; default `permanent`, which initial extraction always keeps).
- `scene_refs`: local references to the locations the opening is set in, primary first; the application drops references that are unknown, duplicated, or not locations. `suggested_title` is a display-only title suggestion that the application may replace; it can be blank.

The request carries the opening narration but no player seed. The wire schema is `world_initialization` (strict) in `Backend/src/story_game/infrastructure/llm/openai_compatible/initial_extraction_wire.py` and has no evidence field. The operation `ExtractInitialWorldState` (`Backend/src/story_game/application/initial_world_extraction.py`) only calls the port and returns `InitialWorldExtraction(candidate, suggested_title)`. `InitializeStory` then passes the candidate to `ApproveInitialWorld` (`Backend/src/story_game/application/approve_initial_world.py`): it normalizes local references (strip, casefold), merges exact duplicate links, phrases the candidate as a `TurnChangeCandidate` (entities as `new_entities`, links as `added_links`, facts as `added_facts`, `scene_refs` as `scene`) and approves it through `ApproveWorldChanges` against an empty `WorldState` (origin `initial_world`). Every extracted character becomes an `ActorProfile` with `ActorRole.NEUTRAL`; the player role is assigned only when the proposal is confirmed. The result is a `WorldState` with empty knowledge, rules and goals; there is no minimum, so even a mostly dropped candidate yields a world.

### Turn extraction schema

`TurnChangeCandidate` is the untrusted delta for one turn: `new_entities`, `entity_updates`, `added_links`, `removed_links`, `added_facts`, `removed_facts`, `deactivated_entities`, `scene`. `deactivated_entities` lists items the narration used up or destroyed (`CandidateRemoval`: handle plus optional evidence); the approval turns each into `DeactivateEntity` stamped with the turn's sequence, drops entries that are not items (`deactivate_not_allowed`), and treats an item handover or put-down (removed `possesses`/`located_in` plus added `possesses`/`located_in` for the same item) like a move: kept or dropped as a pair.

On the turn-extraction wire every item of `added_facts` requires `lifetime`, one of the German words `momentan`, `szene`, `dauerhaft` (the prompt names exactly these); the adapter maps them to `CandidateLifetime`. The approval drops a `momentary` fact on its own (`momentary_fact`) and stores the other two as `FactLifetime.scene` / `permanent`.

A condition, in `new_conditions` of an update and in `conditions` of a new entity (turn and `world_initialization`), is `name` (a short phrase) plus `lifetime`, `momentan` or `anhaltend` (`wire_condition.py`, shared by both schemas); it has no text of its own. `entity_updates` items are `handle`, `new_conditions`, `ended_conditions` (names), `aliases`.

- Existing objects are addressed by handles from the projected world state, prefixed `e` (entity), `l` (link), `f` (fact), for example `e1`, `l3`, `f2` (`extraction_projection` in `Backend/src/story_game/application/story_prompt_sections.py`). The `[register]` section lists every entry as `e3 character Bertram | der Wirt; Wirt` (a last line `(weitere Einträge fehlen)` when it was cut); `[entities]` describes only the detailed ones under the same handles. Removals are `CandidateRemoval(handle, evidence)`; updates are `CandidateEntityUpdate(handle, new_conditions, ended_conditions, aliases, evidence)`: single conditions to add and names of existing ones that ended; `aliases = None` means none named. An update carries no description.
- New objects get a short `local_ref` chosen by the model; links and facts in the same candidate refer to them by that `local_ref`.
- Every new entity states in `same_as` (required in the wire schema, right after `label`) the register handle of the entry that denotes the same thing, also under another name, else `null`; an empty value becomes `None`. It is unchecked model output.
- `scene` is a tuple of `CandidateSceneReference(reference, evidence)`, most relevant first, naming where the narration looks after the turn.
- `TurnExtractionRequest.with_evidence` selects one of two wire schemas named `turn_changes` in `Backend/src/story_game/infrastructure/llm/openai_compatible/turn_extraction_wire.py`: with evidence every change carries a verbatim quote from the narration, without it the field is absent. Evidence is diagnostic only; it stays in `ProposedChange.evidence` and is never persisted.
- On the wire the removal lists are named `removed_links`, `removed_facts` and `deactivated_entities` (each item `{handle}` or `{handle, evidence}`); the `worldstate_extraction` task text uses the same names. A test checks that every snake_case name in an extraction task text exists in the response schema of that task (`Backend/tests/infrastructure/llm/test_prompt_packages.py`).
- The user message has the sections `[language]`, `[world_state]`, `[narration]`; the system message is the joined `system_prompts`. The request contains no player input.

### Prompt packages

A prompt package is a versioned TOML file at `Backend/prompts/<package-id>/<version>.toml` (shipped: `Backend/prompts/story.base/1.toml`):

- `[package]` with `id` and `version`.
- `[[tasks]]` with `id` and `text`. Exactly eleven task ids: `story_initialization`, `story_generation`, `story_summary`, `scene_image_prompt` (prompt style SENTENCES), `scene_image_prompt_tags` (prompt style TAGS), `scene_image_prompt_compact`, `worldstate_initialization`, `worldstate_extraction`, `worldstate_extraction_entities`, `worldstate_extraction_relations`, `worldstate_extraction_facts`.
- `[[categories]]` with `id` and `default`, each with `[[categories.options]]` (`id`, `description`, optional `image_style`: the visual style of a genre for scene images, read only for `genre`). Exactly twelve categories: `genre`, `tone`, `prose_style`, `perspective`, `pacing`, `length`, `control_mode`, `player_agency`, `consequence`, `challenge`, `extraction`, `content_profile`. The option description is the text injected into the prompt when the option is selected.
- `[[directives]]` with `id`, `text`, `selectable = false`, and `tasks` (the task ids the directive applies to): `narrative_boundaries` (story generation and initialization), `npc_agency` (story generation), `genre_plot_variation` (story generation and initialization), and `image_restrictions` and `image_additions` (all scene-image tasks; the admin sets them, an empty `text` means "no effect" and is the only case where a directive text may be empty).

`FilePromptPackageCatalog` (`Backend/src/story_game/infrastructure/llm/prompts.py`) fails closed with `InvalidPromptPackageError` on: unreadable file or invalid TOML; unknown or missing keys; an id or version that differs from the requested reference; duplicate ids; a task set other than the eight ids or a category set other than the twelve; empty options or a default that is not one of the options; `selectable` other than the literal `false`; an empty or unknown task id in a directive; empty or non-text values; and path components (`/`, `\`, `..`, `.`, NUL, empty) in the package id or version. A missing file raises `PromptPackageNotFoundError`, which is distinct from `InvalidPromptPackageError` (both in `Backend/src/story_game/application/llm/prompts.py`).

The catalog ports are owned by the application (`PromptPackageCatalog` in `Backend/src/story_game/application/llm/ports.py`; `PromptPackageSource`, `PromptVersionReader`, `PromptVersionWriter` in `Backend/src/story_game/application/prompt_management/ports.py`). The `*PromptSelectionResolver` classes in `Backend/src/story_game/application/llm/prompt_selection.py` turn a stored configuration into the task's system prompts. For scene images `SceneImagePromptResolver` (task per `PromptStyle`), `CompactImagePromptResolver` and `SceneImageGenreStyleResolver` return a `SceneImagePromptSelection` (task plus restrictions and additions) or the genre style, and `compose_system_prompts` (`application/scene_image/prompt_sections.py`) joins them in a fixed order: task, restrictions, additions, genre style, word limit.

At runtime the prompts come from the database, not from the files:

- `DbPromptPackageCatalog` (`Backend/src/story_game/infrastructure/persistence/postgres/prompt_store.py`) reads the append-only table `system_prompts` (migration `007_system_prompts.sql`).
- At startup `SeedPromptPackages` loads the files through `FilePromptPackageCatalog` and writes a package only when the database holds no version of it. A restart never overwrites an admin's edits; a seed failure is fatal.
- The files stay the originals for `ResetPromptText`, for archive protection of shipped options, and for telling shipped options from custom ones.

### llm.toml

`Backend/configs/llm.toml` is loaded by `TomlLlmConfigurationLoader` (`Backend/src/story_game/infrastructure/configuration/llm.py`) into `LlmConfiguration`:

- `[providers.<id>]` with `base_url` and `timeout_seconds` (shipped: `lmstudio`, `groq`, `gemini`).
- `[task_models]` with exactly `story`, `extraction`, `summary`, `scene_image`; each value is the logical id of a catalog model.
- `[generation_options.<task>]` with `temperature` and optional `max_output_tokens`.
- `[[models]]` catalog entries with `id`, `task`, `provider_id`, `model_id`. Duplicate ids are rejected, the provider must be configured, and a model selected for a task must belong to that task. `LlmConfiguration.resolve(logical_id)` returns the `ModelSelection`.

A task selects its model through its logical id in `[task_models]`. At runtime the effective model and options per task come from the database table `llm_task_settings` (migration `008_llm_task_settings.sql`), resolved by `ManagedGenerationConfigurationResolver` (`Backend/src/story_game/application/model_settings/resolver.py`); `TomlModelSettingsSource` (`Backend/src/story_game/infrastructure/configuration/model_settings.py`) exposes `llm.toml` as the model catalog and as the originals, and `SeedModelSettings` writes the tasks that have no database row at startup. The admin screen changes the stored settings, not the file.

### Providers and secrets

All providers speak the OpenAI-compatible chat protocol through `OpenAiCompatibleClient` (`Backend/src/story_game/infrastructure/llm/openai_compatible/client.py`) and the per-task wire modules in the same package. Provider adapters exist for `lmstudio`, `groq`, and `gemini` under `Backend/src/story_game/infrastructure/llm/<provider>/` (story generation, initialization, initial extraction, turn extraction, summary, and `settings.py`). Groq (default `https://api.groq.com/openai/v1`) and Gemini (default `https://generativelanguage.googleapis.com/v1beta/openai`) require an API key and raise `ValueError` without one; LM Studio needs none. Scene-image prompt writing uses one adapter pair for all providers (`OpenAiCompatibleSceneImagePromptAdapter`, `OpenAiCompatibleCompactImagePromptAdapter`). The `Routing*Adapter` classes in `Backend/src/story_game/infrastructure/llm/provider_router.py` pick the provider adapter per call from `call.model_selection.provider_id` and return `LLMError(CONFIGURATION)` for an unknown provider.

Secrets are never part of tracked files and are never logged:

- Provider API keys come from the gitignored `Backend/configs/llm.secrets.toml` (`[providers.groq] api_key`, `[providers.gemini] api_key`; template `Backend/configs/llm.secrets.toml.example`), merged in on every load.
- The scene-image provider credentials come from the gitignored `Backend/configs/scene_image.secrets.toml` (template `Backend/configs/scene_image.secrets.toml.example`) through `load_modal_credentials` in `Backend/src/story_game/infrastructure/configuration/scene_image.py`.

`Backend/configs/app.toml` holds the non-secret application configuration: `[logging]`, `[story_summary]` (`interval`, `context_segment_count`), `[extraction]` (`parts`, 1–3, default 3), `[scene_image]`, and `[scene_image.modal]`.

## Behavior

### Error family

Every expected model failure is an `LLMError` (`Backend/src/story_game/application/llm/contracts.py`) with a `kind: LLMErrorKind`, a non-empty `message`, `retryable` (default `False`) and `timeout_seconds` (optional, positive; the exceeded time limit, set only for `TIMEOUT` by the OpenAI-compatible adapter from its provider settings). It carries no provider objects, exceptions, or raw responses.

| `LLMErrorKind` | Meaning | `retryable` |
|---|---|---|
| `UNAVAILABLE` | Network failure or HTTP status 500 and above | `True` |
| `TIMEOUT` | Transport timeout or HTTP 408/504 | `True` |
| `RATE_LIMITED` | HTTP 429 | `True` |
| `AUTHENTICATION` | HTTP 401/403, or a missing API key | `False` |
| `MODEL_UNAVAILABLE` | HTTP 404 | `False` |
| `CONTEXT_LIMIT` | HTTP 413 | `False` |
| `INVALID_REQUEST` | Other 4xx | `False` |
| `INCOMPLETE` | The model stopped because it hit the output limit (`finish_reason == "length"`) | `False` |
| `INVALID_RESPONSE` | The provider response is not valid JSON, lacks the expected structure or text content, is empty, or the structured output fails validation in the provider adapter | `False` |
| `CONFIGURATION` | Unknown provider or unusable generation configuration; raised by routers, adapters, and the resolver, never by the transport | `False` |

`Backend/src/story_game/infrastructure/llm/openai_compatible/error_mapping.py` maps the transport error to the `LLMError` of the same kind and copies `retryable` and `timeout_seconds`. `OpenAiCompatibleClient` sets `timeout_seconds` on the `TransportError` for a transport timeout and for HTTP 408/504 from the `timeout_seconds` of the provider settings it resolved for that call. The flag is informational: `ModelCallFailed` is logged as a warning for retryable errors and as an error for others, and nothing retries automatically.

### Story-turn pipeline

`PlayStoryTurn.apply` (`Backend/src/story_game/application/play_story_turn.py`) runs these steps in order, for an input that `SubmitStoryTurn` already stored as `pending` (the request carries its `input_id`; the text is read from the stored input):

1. Load the game and check membership, then require the run to be active (otherwise `RUN_NOT_ACTIVE`). The controlled entity ids may be empty for director control.
2. `SelectStoryTurnContext` (`Backend/src/story_game/application/story_turn_context.py`) selects the context deterministically, without a model call. The defaults of `SelectionBudget` (`Backend/src/story_game/application/story_turn_context_models.py`) are 15 entities, 20 facts, 10 goals, 2 recent turns, and 3 summary segments; the composition root overrides only the summary segment count from `context_segment_count` in `app.toml`.
3. `GenerateStory` (`Backend/src/story_game/application/generate_story.py`) calls `StoryGenerationPort`.
4. If world tracking is enabled, `ExtractStoryTurnChanges` (`Backend/src/story_game/application/extract_story_turn_changes.py`) selects its own excerpt with `SelectExtractionExcerpt` (`Backend/src/story_game/application/select_extraction_excerpt.py`) after the narration, from the world before the turn, the controlled entities and the new narration, and calls `TurnExtractionPort` with the new narration and that projected excerpt only; the player's input is not sent to extraction. `ApproveStoryTurnChanges` (`Backend/src/story_game/application/approve_story_turn_changes.py`) delegates the item-wise approval to `ApproveWorldChanges` (`Backend/src/story_game/application/approve_world_changes.py`), builds the approved change set and checks it against the `GameState`. With world tracking disabled the change set is empty and no extraction call is made.

   With `[extraction] parts` above 1 the extraction runs as parallel calls (`ExtractionPart`: entities with scene, because only that call knows the places it creates, relations, facts; `parts = 2` groups entities with relations). `TurnExtractionRequest.parts` selects the areas; the wire schema holds only those and is named `turn_changes_<parts>`. Each call gets only its sections of the one projection (entities: `scene`, `register`, `entities`; relations: `scene`, `register`, `relations`; facts: `register`, `facts`), so handles are the same in all. Calls without the entities part name new entities; `MergeExtractionParts` resolves them. A failed part is retried once; if it fails again the turn fails.
5. When `(current_turn_sequence + 1) % summary_interval == 0`, `StorySummaryPort` condenses the last `summary_interval` turns including the new one. `summary_interval` defaults to 4 in `PlayStoryTurn` and to 4 in `StorySummarySettings` (`Backend/src/story_game/infrastructure/configuration/app_config.py`); the shipped `app.toml` sets 1. A summary failure does not abort the turn: it is reported as `summary_failure` on `PlayedStoryTurn` and the turn is committed without a segment.
6. `CommitCompletedTurn` (`Backend/src/story_game/application/game_state/commit_completed_turn.py`) writes turn, approved changes, and summary segment, and sets the turn's stored player input to `done`, in one revision-checked atomic transaction. The input was stored before the first model call; `ExecuteStoryTurn` marks it `failed` when the turn fails (`LLMErrorKind.TIMEOUT` becomes `StoryTurnErrorKind.MODEL_TIMEOUT` carrying `timeout_seconds`). All model calls happen outside that transaction.

Approval is item-wise (`story-turn` rule 4) and shared by turns and the initial extraction. `ApproveWorldChanges` (request `ApproveWorldChangesRequest(world, candidate, origin, entity_handles, link_handles, fact_handles)`; the handle maps are empty at game start; result `ApprovedWorldChanges(operations, dropped, expired)`) applies fixed rules without a model. First `ReplaceTextHandles` replaces the `e` handles and the `local_ref`s of new entities in every text to be stored by the name and takes out the handles of links and facts (`CleanCause` `handle_in_text`). `FindBodyPartItems` then drops new items that are only a body part or gesture of a character, with or without naming the character (`body_part`, with their dependents), and `CheckItemDeactivations` settles the deactivations: an item named by `entity_updates` or `added_links` stays (`still_in_use`), a validly deactivated one does not count as existing below. It then asks `RedirectDuplicateEntities` which new entities already exist: under their name (cause `duplicate_name`), else by a valid `same_as` (cause `same_as`; an invalid one is ignored). Their local reference then stands for the existing or earlier new entity, their description and conditions are not used, and each is recorded as dropped with that cause (no code). Conditions go through `ApplyConditionChanges` (new entities and updates, also at game start): momentary ones are not stored, a present one is not added again, ending an unknown one changes nothing. Several updates of one entity build on each other; an update of which nothing is left yields no operation and is not dropped. The description of an existing entity never changes. What was changed in an item that is not dropped is recorded by `ReportCleanedItems` as `ProposalItemCleaned` (area, index, `CleanCause` `momentary_condition`, `unknown_condition`, `handle_in_text` or `followed_scene`, count, `content_id`). Every update of an entity carries the union of its aliases, those of all updates and those of the redirects; an existing entity that gains a name also gets its own `UpdateEntity` before all other operations. Of two equal links about a redirect target the first stays and the second is a `duplicate`, and such a place stands once in the scene. It then builds units (a new entity, a move pair of removed and added `located_in`, single items), applies them in the order new entities, updates, removed links, added links, removed facts, added facts to a working `WorldState` copy (`WorldState.apply_operation`) and drops what fails together with its dependents (links, facts, updates and scene entries of a dropped new entity). A conflict with another item of the same proposal (two places or two possessors) drops both and re-runs the fold. After the redirects `FollowScene` completes the moves the proposal left open: a removed `located_in` of a character or creature for which no added `located_in` can be resolved gets one to the main scene location of the proposal (its first scene entry that is a location), if that is another place; the added link counts as an item, forms a pair with the removal and is reported as `CleanCause` `followed_scene` on the removal. In the units a removal still unpaired is dropped (`KeepLastLocation`, `location_without_successor`). While folding, a fact or link equal to one active at that point (removals applied, earlier additions included) is dropped (`FindEqualEntry`, `duplicate`; facts are also equal when only one of them names a subject); a restated scene fact does not expire. A scene fact stated again as permanent is added as a new permanent fact; the old one ends with its scene. An unknown or shadowing `local_ref` makes the new entities with it and everything naming it unusable; they are dropped. Scene entries are applied last; if none survives the previous scene stays. Every dropped item is recorded as `ProposalItemDropped` (area, index, `InvariantCode`, `DropCause`, dependency, kinds, `content_id`; its text goes to the content log), plus one `ProposalPartiallyApproved` (counts, WARNING) per proposal that dropped anything and one `ProposalApproved` (counts, INFO) for every approved proposal; all three carry `proposal` (`turn` or `initial_world`). `expired` holds the `DeactivateFact` operations of a change of scene: after the fold the policy `SceneFactExpiryPolicy` (`Backend/src/story_game/application/scene_fact_expiry.py`, request `SceneFactExpiryRequest(world, new_scene_location_ids)`) names the active `scene` facts of the world before the turn when its `primary_scene_location()` is not among the approved new scene locations (nothing without new or previous locations); the approval leaves out facts the same proposal removes and needs a `sequence`. They are applied after the scene operation, are no proposal items (not counted, not in the `ProposedChangeSet`) and are part of the `ApprovedChangeSet`. The result is `Success` even if nothing is approved; the turn is still narrated. The proposal itself is never persisted.

## Related

- [LLM integration architecture rules](../architecture/llm-integration.md)
- [Catalog: Application](./catalog-application.md)
- [Catalog: Infrastructure](./catalog-infrastructure.md)
- [Interface: Domain model](./domain-model.md)
