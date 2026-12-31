# Interface: Domain model

## Purpose

The domain layer holds the canonical, durable game state and every invariant that protects it. It knows nothing about HTTP, PostgreSQL, an identity provider or an LLM provider. Owner: domain layer, `Backend/src/story_game/domain/`. All other layers (application, API, persistence) construct and read these types; they must not bypass the domain invariants.

## Use

### Structure

```text
GameRun                      id, name, status, members, current_revision, created_at, updated_at
└── GameState (one per revision)
    ├── GameConfiguration    language, PromptProfile, narrative_boundaries, prompt package id + version
    ├── WorldState           entities, links, facts, knowledge, rules, goals, scene_location_ids
    └── StoryState           turns, summary segments, current_turn_sequence, optional initialization
```

A `GameState` is immutable and revisioned. One fully stored revision is sufficient to resume play.

| Type | Module | Key fields / rules |
|---|---|---|
| `StableId` | `value_objects.py` | Wraps `uuid.UUID`. `StableId.new()` creates a `uuid4`. `StableId.parse()` raises `ValidationError` for non-UUID text. |
| `StateRevision` | `value_objects.py` | Integer ≥ 1; `.next()` returns `+1`. |
| `StorySequence` | `value_objects.py` | Integer ≥ 1 (turn number). |
| `GameRun` | `game_run.py` | `id`, `name` (non-empty, **not unique**), `status`, `current_revision`, `members`, `created_at`, `updated_at` (both timezone-aware, `updated_at >= created_at`). Member identities `(issuer, subject)` are unique. |
| `GameRunMember` | `game_run.py` | `issuer`, `subject` (identity at the provider, plain text), `game_role`, `controlled_entity_ids` (0..n unique `StableId`). No credentials are stored. |
| `GameState` | `game_state.py` | `run_id`, `revision`, `configuration`, `world`, `story`. |
| `GameConfiguration` | `configuration.py` | `language`, `prompt_profile`, `narrative_boundaries` (stripped, unique), `prompt_package_id`, `prompt_package_version`, `quests_enabled` (default `true`; whether the run has a main quest, stored goals stay when disabled). |
| `PromptProfile` | `configuration.py` | See [Prompt profile](#prompt-profile). |
| `WorldState` | `world.py` | See [WorldState](#worldstate). |
| `StoryState` | `story.py` | See [StoryState](#storystate). |
| `ApprovedChangeSet` | `changes.py` | `proposal_id`, `base_revision`, `changes` (tuple of `StateOperation`). |

Enumerations:

| Enum | Values |
|---|---|
| `GameRunStatus` | `draft`, `active`, `paused`, `completed` |
| `GameRole` | `owner`, `player` |
| `EntityKind` | `character`, `location`, `item`, `creature`, `faction` |
| `ActorRole` | `player`, `npc`, `neutral` |
| `RelationKind` | `located_in`, `possesses`, `contains`, `member_of`, `knows`, `allied_with`, `hostile_to`, `related_to` |
| `VisibilityScope` | `public`, `player_known`, `actor_known`, `director_only` |
| `GoalKind` | `main`, `side` |
| `GoalStatus` | `open`, `completed`, `failed`, `abandoned` |

### Identity rules

- Every identity owned by the game is a `StableId` (UUID): game runs, entities, links, facts, rules, goals, turns and all internal references. New values are generated in application code (`StableId.new()`, `uuid4`) before they reach persistence. Human-readable names live in separate fields (`GameRun.name`, `WorldEntity.label`, `Goal.title`, description fields).
- Identifiers owned by other systems stay plain text: the provider's `issuer`/`subject`, prompt package id and version, provider and model identifiers, prompt-profile option ids, and the local references inside an LLM candidate.

### Prompt profile

`PromptProfile` fields (all strings; the domain only requires non-empty values):

| Field | Required | Default in the domain | Note |
|---|---|---|---|
| `genre` | yes | – | |
| `tone` | no | `None` | `None` means "no tone selected": nothing is rendered into the prompt. It is **not** the catalog option `balanced`. |
| `prose_style` | yes | – | |
| `perspective` | yes | – | |
| `pacing` | yes | – | |
| `length` | no | `"standard"` | |
| `control_mode` | yes | – | `player` or `director` (checked by the application, see matrix below). |
| `player_agency` | yes | – | Stored always; projected into the prompt only in `player` control mode (`application/llm/prompt_selection.py`). |
| `consequence` | yes | – | |
| `challenge` | yes | – | |
| `content_profile` | yes | – | |

That is ten required keys plus the optional `tone`. `PromptProfile.selections()` returns the ordered tuple of `(category, option_id)` pairs; `tone` is included only when it is not `None`.

Validation is split on purpose:

- Domain (`domain/configuration.py`): structure only (non-empty strings, stripped, unique boundaries).
- Application (`application/game_state/prompt_profile_validation.py`, `PromptProfileValidator`): every option id must exist in the referenced prompt package. There is no silent fallback to a default option; an unknown id is returned as `InvalidPromptSelection(category, option_id)`. `CreateGameRun` and `UpdateGameConfiguration` run this check before writing.
- Defaults (`api/default_configuration.py`, `DEFAULT_GAME_CONFIGURATION`) only pre-fill a request that omits fields. The complete profile is always stored per revision. Defaults: language `de`; genre `dark_fantasy`, tone `None`, prose_style `balanced`, perspective `third_person_limited`, pacing `balanced`, length `standard`, control_mode `player`, player_agency `strict`, consequence `balanced`, challenge `balanced`, content_profile `teen`; package `story.base` version `1`.

Perspective × control mode (enforced by `validate_initialization_choices` in `application/initialization_policy.py`, in this order):

| Check | Rule | Failure kind |
|---|---|---|
| Control mode value | Must be `player` or `director`. | `invalid_configuration` |
| Perspective vs. control | `first_person` and `second_person` are invalid with `director` control. `third_person_limited` and `third_person_omniscient` work with both. | `invalid_configuration` |
| Player seeds | `player` control needs exactly one controllable-character seed. `director` control allows 0..n. | `missing_player_character` |
| Seed names | Unique, compared case-insensitively. | `duplicate_controllable_character` |

Not part of the stored configuration: provider URLs, credentials, raw prompts, running model calls, and the global per-task model choice (that lives in `configs/llm.toml` plus the `llm_task_settings` table, see [persistence.md](./persistence.md)).

### WorldState

`WorldState(entities, links, facts, knowledge, rules, goals, scene_location_ids)` is the structured truth of the game. Inventory and location are derived from links and are not stored twice. Helpers: `entity(id)`, `goal(id)`, `fact(id)`, `inventory(owner_id)` (actors only), `location_of(entity_id)`, `primary_scene_location()`.

| Element | Fields | Invariants |
|---|---|---|
| `WorldEntity` | `id`, `kind`, `label`, `description`, `actor` (`ActorProfile(role)`), `conditions` (`Condition(name, description)`), `aliases`, optional `inactive_at` (`StorySequence`), optional `active_since` (`StorySequence`), optional `inactive_reason` (`InactiveReason`: `used_up`, `left`, `tidied`), `profile` (`CharacterProfile`, see below) | `profile` is empty unless the kind is `character` (`ENTITY_PROFILE_KIND`). `actor` is allowed only for `character`, `creature`, `faction`. The kind of an existing entity cannot change (`UpdateEntity`); its label only once, for a character whose name is not settled (see "Character profile"). `inactive_at` set = history only (see below). |
| `EntityLink` | `id`, `source_id`, `target_id`, `kind`, `visibility`, optional `quantity`, `description` | Both ends exist, no self-link. `quantity` ≥ 1 and only for `possesses`/`contains`. Relation rules below. |
| `Fact` | `id`, `statement`, `visibility`, optional `subject_id`, optional `inactive_at` (`StorySequence`), optional `active_since` (`StorySequence`), `lifetime` (`FactLifetime`: `permanent` (default), `scene`) | `subject_id` must be an existing entity. `visibility.scope = actor_known` requires `actor_id`; every other scope forbids it. |
| `KnowledgeEntry` | `actor_id`, `fact_id`, `learned_at`, optional `forgotten_at` (both `StorySequence` turn numbers) | Actor must be an actor entity, fact must exist, one entry per (actor, fact), `forgotten_at >= learned_at`. An entry with `forgotten_at` is history: it does not count as knowledge. |
| `WorldRule` | `id`, `statement`, `visibility` | Unique id. |
| `Goal` | `id`, `kind`, `title`, `description`, `status`, `owner_entity_ids`, optional `started_at` and `ended_at` (`StorySequence`; no `started_at`: from the opening), `stages` (1 to 3 `GoalStage(text, target 1–5, entries)` with `GoalStageEntry(name, counted_at)`; left out, one stage named like the title, full when `completed`) | Owners exist, are unique and are player characters (`goal_owner_not_player`); none: the goal belongs to the story. `ended_at` is set exactly while the status is not `open` and is not before `started_at` (`goal_period_invalid`). At most one open `main` goal per `WorldState` (`goal_main_already_open`). A stage never holds more entries than its `target` (`goal_stage_full`); a goal is `completed` exactly when every stage is full (`goal_completion_invalid`). No percentages or sub-goals. |
| `scene_location_ids` | ordered list of location ids | Unique, existing, kind `location`. The first entry is the primary scene location. |

**Purpose of facts.** A `Fact` is a truth about the world that can influence later action (age, kinship, debts, promises, secrets, lasting consequences); it lasts either permanently or only for the current scene (a barred door). Actions, spoken lines, moods and postures are `momentary` and never become a `Fact`: the last turns and the summary already carry them. Links, conditions and entity descriptions already carry the state and are not repeated as facts. An item (`EntityKind.ITEM`) is a self-contained, tangible thing someone can own or hand over; body parts and body features, bodily fluids, light, shadows, sounds and smells are not items. The extraction prompts state the item rule (`worldstate_extraction`, `worldstate_extraction_entities`). For facts, `worldstate_extraction` and `worldstate_extraction_facts` ask the model to classify every fact and the approval drops the `momentary` ones, also at game start (`worldstate_extraction_opening` says that lasting circumstances from before the opening are permanent); the domain does not enforce it. **Conditions** say what lasts (a broken arm, being tied up). The extraction classifies every condition as `momentan` or `anhaltend` and the approval does not store momentary ones, also at game start. A turn adds or ends single conditions of an existing entity and never changes its `description`, which says who or what it is (`story-turn` rule 4, see [llm-integration.md](./llm-integration.md)).

Relation rules for links (`domain/world.py`):

| Kind | Rule |
|---|---|
| `located_in` | Target must be a `location`. Nesting of locations also uses `located_in`, never `contains`. At most one `located_in` per source entity. |
| `possesses` | Source must be an actor, target must be an `item`. At most one owner per item. |
| `contains` | Must not target a `location`. |
| `member_of` | Target must be a `faction`. |
| `knows` | Both ends must be actors. |
| `allied_with`, `hostile_to`, `related_to` | No kind-specific constraint beyond the general link invariants. |

Every collection requires unique ids. `remove_fact` also removes the knowledge entries that refer to the fact.

#### Scene pointer

`scene_location_ids` states where the narration is looking. `located_in` states where an entity is. They are deliberately independent: in `director` control mode a scene can be narrated in which the controlled character does not appear, so scene locations cannot be derived from `located_in` and must not be removed as redundant state. The initial value comes from the initial world extraction; later turns move it with `SetSceneLocations`.

### StoryState

`StoryState(turns, summaries, current_turn_sequence, initialization)` is the concrete prose chronology.

| Type | Fields | Rules |
|---|---|---|
| `StoryTurn` | `id`, `sequence`, `player_input` (`None` when the player let the story continue, never empty), `narration`, `based_on_revision`, `resulting_revision`, `completed_at`, `input_id` (optional; the stored player input the turn answers, set by the persistence reader and the commit) | `resulting_revision == based_on_revision + 1`; `completed_at` timezone-aware. A turn exists only once it is complete. |
| `StorySummarySegment` | `from_sequence`, `through_sequence`, `text`, `based_on_revision` | Segments are gapless, chained to the previous segment, never cover future turns, and are never rewritten. |
| `StoryInitialization` | `prompt`, `narration`, `completed_at` | Optional opening prose with its initial prompt. |

`StoryState` invariants: turns are gapless from sequence 1; `current_turn_sequence == len(turns)`; `add_turn` requires the next sequence. Continuation options returned by story and initialization calls are UI data and are not part of `StoryState`; the run keeps only the latest set beside the state (`game_runs.continuation_options`). Chapters, scenes, story threads and a generic story event do not exist; structured facts (location, possession, an opened door) belong to `WorldState`.

### State changes

An LLM never changes state directly. An unapproved proposed change set is a transient application value. The application validates it and produces an `ApprovedChangeSet(proposal_id, base_revision, changes)` of typed `StateOperation` values:

| Operation | Effect |
|---|---|
| `CreateEntity`, `UpdateEntity` | Add an entity; replace an existing entity by id with a new value (kind is immutable). |
| `EditCharacter` | The user's own edit: replace description and profile of an active character and, when given, `name` and `aliases` (`None` keeps them; blanks, repeated names and the name itself drop out of the aliases, `distinct_aliases`). Never part of a turn. |
| `AddLink`, `RemoveLink` | Add or remove a link. |
| `AddFact`, `RemoveFact` | Add a fact; remove a fact together with the knowledge entries about it. |
| `DeactivateFact`, `ReactivateFact`, `DeactivateEntity`, `ReactivateEntity` | Set or clear `inactive_at` (a `StorySequence`) on a fact or entity: it stays in the world as history but leaves every prompt input. |
| `SetFactVisibility` | Replace the `visibility` of an existing fact. |
| `GrantKnowledge` | Record that an actor knows a fact. A forgotten entry of the same actor and fact is replaced; the new one stands last, since the order says who knew a fact first. |
| `ForgetKnowledge` | `actor_id`, `fact_id`, `at`: set `forgotten_at` on the entry; the fact stays. Rejected when the actor does not or no longer know it (`KNOWLEDGE_NOT_KNOWN`). |
| `AddGoal`, `UpdateGoal` | Create or update a goal. |
| `SetSceneLocations` | Replace the scene pointer; an empty tuple clears it. |

There is no operation to remove an entity or a goal, and none to add a rule.

**Active since.** `active_since` is the turn a fact or entity is active since (the opening is 1); `None` means from before it was stored and counts as old. It is set on creation and set anew by `ReactivateFact` / `ReactivateEntity` (both carry it). It is not part of the API.

**Why an entity left.** `DeactivateEntity.reason` is stored as `inactive_reason`: `used_up` (the turn consumed or destroyed it, it never comes back), `left` (scene change), `tidied`. `None` on an inactive entity means it left before this was stored. Reactivating clears it. It is not part of the API.

**Inactive facts and entities.** `inactive_at = None` means active. `RemoveFact` says "no longer true" and deletes the fact from the current state; deactivating says "still true, no longer relevant" and keeps it as history. Rules: deactivating or reactivating twice is rejected (`ALREADY_INACTIVE`, `NOT_INACTIVE`); an entity in `scene_location_ids` cannot be deactivated and a scene cannot point at an inactive location (`SCENE_LOCATION_INACTIVE`); new links, facts about, updates of or knowledge about an inactive entity or fact are rejected (`INACTIVE_REFERENCED`). Existing links, facts and knowledge on an inactive entity stay unchanged and are hidden by the active views `WorldState.active_entities`, `active_facts` (also hides facts about inactive entities), `active_links` (both ends active) and `active_knowledge` (which also leaves out forgotten entries); `inventory` lists active items only. Every prompt input (context selection, extraction projection, scene image) reads only these views. Architecture rule 10 does not apply to world data: inactivity is state in the `WorldState` changed by `StateOperation`, with no purge.

**Fact lifetime.** A `permanent` fact stays; a `scene` fact counts until the scene changes, then the turn deactivates it (`story-turn` rule 4, see [llm-integration.md](./llm-integration.md)). The domain only stores the value. Facts from game start and facts stored before the field existed are `permanent`. A momentary statement is not a lifetime: it never becomes a `Fact`.

**Character profile.** `CharacterProfile` (`domain/character_profile.py`) holds six optional fields: `gender` (`Gender`: `male`, `female`, `diverse`; `None` means "not known") and the texts `age`, `appearance`, `background` (occupation and origin, not the role in the game), `traits` (lasting, no moods) and `abilities` (`PROFILE_TEXT_FIELDS`), each at most `PROFILE_FIELD_MAX_LENGTH` (300) characters (`PROFILE_FIELD_TOO_LONG`), where an empty string means "not known". `PROFILE_FIELDS` is the fixed order of all six. The age is free text on purpose: stories say "Mitte 30", and nothing computes with it. `UpdateEntity` may fill an empty field but never change or empty a filled one (`ENTITY_PROFILE_CHANGE`); `EditCharacter` may do both and sets `edited_by_user`. That mark is not shown to a model; `GameState.rewound_to` uses it to keep the user's edits (name, aliases, description and profile) for every character that exists in the target revision.

**Settled name.** `CharacterProfile.name_settled` says that the label of the character is its settled name. `UpdateEntity` may change a label only for a character whose name is not settled, and then has to settle it and keep the old label as an alias (`ENTITY_LABEL_CHANGE`); it never takes the mark back (`ENTITY_PROFILE_CHANGE`). `EditCharacter` with a new name settles it too, and so does the character the user created at the start of the game. Changing only aliases or the profile does not settle a name. In games from before this mark no name is settled. Names a turn or the user gives have at most `CHARACTER_NAME_MAX_LENGTH` (100) characters; the domain does not check labels, because older ones may be longer.

`GameState` entry points:

| Method | Result | Preconditions |
|---|---|---|
| `apply(ApprovedChangeSet)` | Next revision without a story change | Argument must be an `ApprovedChangeSet` (else `ChangeRejectedError`); `changes.base_revision == revision` (else `RevisionConflictError`); each operation must satisfy the `WorldState` invariants (else `ValidationError`/`InvalidReferenceError`) |
| `reconfigure(configuration, base_revision=)` | State-only revision with a new configuration | `base_revision == revision` |
| `rewound_to(target)` | Next revision copying world and story of an older revision of the same run, keeping the current configuration and the characters the user edited | `target.run_id == run_id`, `target.revision < revision` (else `ChangeRejectedError`) |
| `complete_turn(changes, turn, new_summary_segment)` | Next revision with world changes, the `StoryTurn` and an optional summary segment | `turn.based_on_revision == revision`, `turn.resulting_revision == revision.next()`, `changes.base_revision == revision` |
| `validate_members(members)` | – | Every controlled entity id of every member is an existing entity with an actor of role `player`. |

## Behavior

- Violations raise `DomainError` subclasses (`domain/errors.py`): `ValidationError` (with subclass `InvalidReferenceError`), `RevisionConflictError`, `ChangeRejectedError` (not an `ApprovedChangeSet`, or an unsupported operation). Messages are German text; callers must match on the type, not on the text. `ValidationError` carries `code` (`InvariantCode`, default `UNCLASSIFIED`) and `subject_id` (`StableId | None`, the affected object; for a link its link ID); every `WorldState` invariant and the `EntityLink`/`WorldEntity` checks set them.
- A wrong base revision raises `RevisionConflictError`; the application maps it to a run conflict (HTTP 409, see [http-api.md](./http-api.md)).
- The domain accepts only an `ApprovedChangeSet` whose `base_revision` equals the current revision.
- A completed turn forms world changes, `StoryTurn`, the optional new summary segment and the new revision together. The persistence adapter stores them in one transaction ([persistence.md](./persistence.md)).
- Prompt resolution, model call, raw model response, extraction result, proposal and validation result are never part of the persisted domain state.
- Workflow status (for example "initialization running") is not part of `GameRun` or `GameState`.
- Timestamps in `GameRun`, `StoryTurn` and `StoryInitialization` must be timezone-aware.

## Related

- [../architecture.md](../architecture.md): binding layer rules (domain has no outward dependencies).
- [./persistence.md](./persistence.md): how these types are stored per revision.
- [./http-api.md](./http-api.md): transport shapes (`GameDocument`) and error mapping.
- [./application-composition.md](./application-composition.md): the operations that build and approve change sets.
- [../architecture/llm-integration.md](../architecture/llm-integration.md): world extraction, candidate validation, prompt projection.
- Code: [domain package](../../../Backend/src/story_game/domain/), [initialization_policy.py](../../../Backend/src/story_game/application/initialization_policy.py), [prompt_profile_validation.py](../../../Backend/src/story_game/application/game_state/prompt_profile_validation.py), [default_configuration.py](../../../Backend/src/story_game/api/default_configuration.py).
