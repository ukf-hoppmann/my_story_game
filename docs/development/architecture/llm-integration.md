# Binding LLM integration architecture

This file is the authoritative scoped architecture contract listed in the
`## Scopes` table of `architecture.md` for model invocation, prompt preparation,
provider and model adapters, and model-derived outputs. The root architecture
contract remains binding together with this scope.

## 1. Task-specific application contracts

- Every model-backed application capability MUST retain a domain-specific,
  application-owned port with a specifically typed request and success value.
- Application contracts MAY share a typed generic generation-call value, but a
  shared value MUST NOT replace task-specific ports or become a universal
  `LLMService` accepting arbitrary dictionaries or unrelated capabilities.
- A model invocation contract MUST bind one concrete request type to one
  concrete success-data type and MUST use the root architecture's closed
  `Success[DataT] | Failure[ErrorT]` result contract.
- Model and provider failures expected by application workflows MUST be exposed
  through an application-owned, provider-independent `LLMError` family.
  Provider exceptions, status codes, and raw response objects MUST NOT cross
  the port.

## 2. Application-owned prompt meaning

- The Application layer MUST decide which configuration, WorldState,
  StoryState, player input, generated prose, and other Domain information is
  relevant to one model invocation.
- Selected input MAY contain a complete Domain state or complete values selected
  from it. Code MUST NOT construct a partially populated canonical Domain value
  merely to represent prompt context.
- The Application layer MUST own the domain-specific prompt structure,
  including the role of system instructions, context, current input, and the
  expected task result.
- Adapter code MUST NOT select relevant game data, invent domain-specific
  prompt content, judge narrative plausibility, approve extracted changes, or
  decide which candidate changes enter canonical state.

## 3. Model selection and technical options

- Provider and model selection MAY be configurable through the UI and known to
  the backend, but use cases MUST NOT branch on a concrete provider, endpoint,
  SDK, or native response shape.
- A shared generation call MAY carry typed model selection and a place for
  generation options. Concrete option fields MUST be introduced only when their
  semantics and provider support are defined.
- Secrets MUST remain outside application requests, persisted game
  configuration, and repository model catalogs. Infrastructure MUST resolve
  them from the approved runtime secret source.
- Exception for image accounts: only when an admin creates or changes an image
  account, the request MAY carry its access data. They MUST be stored only
  encrypted, with a key kept outside the database, and MUST NOT be returned to
  the caller.
  Enforced by: `Backend/tests/api/test_image_accounts_api.py`.

## 4. Infrastructure adapters and provider clients

- An infrastructure adapter MUST implement an application-owned model port and
  translate between its stable typed contract and one provider/model
  combination.
- A provider client SHOULD own only technical communication such as HTTP or SDK
  calls, authentication transport, timeouts, and raw provider request/response
  representations.
- Provider-format mapping and provider-error translation MUST remain in the
  provider adapter. Model-specific normalization MAY be added only when that
  model demonstrably differs from the standard output accepted by the port.
- The composition root MUST select the configured provider client, provider
  adapter, and optional model normalization. Application workflows MUST remain
  unaware of that concrete combination.
- An adapter MAY serialize the same stable input as JSON, named text sections,
  multiple messages, or a flat prompt. That choice MUST NOT change the
  domain-specific meaning of the request.

## 5. Story-generation boundary

- A Story-generation request MUST distinguish system prompts, relevant game and
  narrative configuration, relevant WorldState data, relevant StoryState data,
  and the current user prompt or, when the player gave none, the continuation
  instruction.
- The Application layer MUST assemble those values before invoking the model
  port. The adapter MUST only render and transport the prepared meaning.
- A successful Story-generation result MUST contain normalized story prose.
  Empty, incomplete, or technically invalid output MUST NOT be represented as a
  successful story.
- A successful Story-generation result MAY also contain a set of transient
  suggested next-action choices for the player. Such choices MUST NOT be
  treated as canonical narrative content, MUST NOT be persisted as part of
  `GameState` or a `StoryTurn`, and remain pure UI presentation data. They MAY
  be stored once per run, beside the game state, so that they survive a reload:
  only the latest set is kept, every committed turn replaces it, a rewind
  empties it, and nothing but the presentation layer reads it.

## 5a. Story-initialization boundary

- A Story-initialization request MUST distinguish system prompts, relevant
  narrative configuration, the initial user prompt, and any caller-provided
  player-character seed. Because it executes before canonical WorldState and
  StoryState values exist, it MUST NOT require or fabricate either context.
- Player identity MUST be confirmed by the caller before it takes effect.
  Initial extraction MAY freely propose any narratively established character
  without designating a player role; the caller assigns player or non-player
  roles per character when confirming the resulting proposal (see §6b). Player
  control MUST result in exactly one confirmed player-character; director
  control MAY result in zero or more confirmed player-characters. First- and
  second-person narration MUST be invalid with director control.
- With player control the caller MAY omit the player-character seed; more than
  one seed MUST be rejected before a model call. Without a seed the Application
  MUST instruct the model to take the main character from the initial prompt and
  to name it. The proposal MAY suggest a character labelled with a narrator
  pronoun (§6a-2) as the player; the caller still decides at confirmation (§6b).
- Player agency MUST affect only player control. Director control MUST describe
  user control over a scene or cast and MUST NOT be implemented as permission
  for the model to pre-empt a player character's decisions.
- Until those player-character and mode rules are implemented, the existing
  transient opening operation MUST NOT be exposed as a complete supported game
  start or persisted as one.
- The Application layer MUST assemble the request and create a complete
  transient StoryState from successful normalized opening prose. The provider
  adapter MUST only render and transport the prepared request.
- A successful Story-initialization result MAY also contain a set of
  transient suggested next-action choices for the player, under the same
  rule as §5: never canonical narrative content, never persisted as part of
  `GameState` or a `StoryTurn`, pure UI presentation data. They are stored with
  the run only when the caller confirms the proposal.
- A successful Story-initialization result MAY contain a suggested title. It is
  a display suggestion; without one the Application uses its default title.
- Story initialization alone MUST NOT persist a GameState. Canonical
  persistence remains unavailable until the separate initial WorldState
  extraction and validation workflow has completed successfully.

## 6. Extraction boundary

- An Extraction request MUST distinguish system prompts, the latest generated
  story text, and the relevant current WorldState data used for comparison.
- A successful Extraction result MUST contain typed, structured candidate data
  for its declared extraction scope. It MUST NOT masquerade as already approved
  canonical state.
- Technical parsing and structural schema validation MUST occur before the
  adapter returns success. Narrative plausibility, reference validity, Domain
  invariants, and change approval MUST remain Application/Domain concerns.
- Combined and specialized Extraction calls MAY use different prompts and input
  projections. Their orchestration MUST remain an Application workflow concern,
  and they MUST converge on one shared downstream validation, approval, and
  turn-completion path.
- When Extraction compares against an existing world, its projection MUST give
  every addressable object a short handle valid for that one call, and the
  model MUST address existing objects only through those handles. Labels are
  not sufficient because equally named entities are allowed. Stable IDs MUST
  NOT be used for this: they cost far more tokens, and a single mistyped
  identifier would cost the proposal an item. Genuinely new objects keep using
  local references. The Application MUST resolve both forms; a local reference
  that shadows a handle or is used twice is unusable, so the new entities with
  it and everything naming it are dropped (scope `story-turn`, rule 4).
- When Extraction is split into calls that run at the same time, a call MAY name
  a new entity proposed by another call by its name from the narration. The
  Application MUST resolve that name to the other call's local reference when
  it merges the results, only for new entities and only on exactly one match of
  label or alias. Existing objects are still addressed only through handles.
- Specialized partial results MAY remain transient while failed calls are
  handled, but they MUST enter the root architecture's canonical-state boundary
  only as one complete, validated turn result.
- Supporting evidence MAY be retained on transient review proposals. Initial
  Extraction MUST NOT be completed until canonical Fact and WorldRule values no
  longer require or persist that evidence, and model-produced evidence MUST NOT
  be copied into canonical state merely because a model produced it.
- Every character newly created by the approval of a story turn MUST be
  assigned the neutral actor role, as in §6a; entities of other kinds MUST NOT
  receive an actor role. Without the role the link in which a new character
  possesses an item would be dropped under the Domain invariant.
- A turn proposal and the initial extraction at game start are approved item
  by item through the shared world-change approval (scope `story-turn`, rule
  4): an item that cannot be resolved or violates a Domain invariant is dropped
  with its dependents, not the whole proposal.
- The Domain keeps allowing equally named entities, but the approval of a turn
  proposal MUST NOT create one: a new entity that names an existing one is
  redirected to it (scope `story-turn`, rule 4).
- Extraction MAY state for a fact which characters know, learn, or forget it and
  whether the narration keeps it secret. It MUST NOT choose a visibility; the
  Application derives the visibility from both and from the player roles.

## 6a. Initial WorldState extraction

- The initial WorldState MUST be extracted by the same operation, port,
  schema, and split as a turn (§6), run against an empty WorldState after
  successful Story initialization. The only difference MAY be one additional
  prompt task for the opening. The request carries no player-character seed,
  initial user prompt, or Story prompt category. Of the result only new
  entities, links, facts with who knows them, and the scene are used.
- A candidate character MAY carry a profile (age, gender, appearance,
  background, traits, abilities). Extraction fills only what the narration
  states and leaves the rest empty; it MUST NOT invent a value.
- The scene reference names where the opening is set. It is a separate
  statement from where entities are located: location links say where something
  is, the scene says where the narration currently looks. Both are required
  because director control MAY narrate a scene that the controlled character is
  not part of, so the scene MUST NOT be derived from any entity's location.
  The model MUST return the scene as ordered local references to extracted
  locations, most relevant first. The Application MUST map them to stable IDs;
  a reference that is unknown, duplicated, or not a location is dropped (§6).
  When no scene reference leads to a location, the first unknown reference that
  has the form of a name becomes a new location with that name.
- A model MAY return zero or more characters in every supported perspective,
  including one that narratively matches a caller-provided seed. Every
  extracted character MUST be assigned the neutral actor role by the
  Application at this stage; no character is created, altered, or excluded by
  the Application on the model's behalf here, except by the seed
  reconciliation of §6a-2 and by the shared approval (§6). Promoting a
  character to the player role is exclusively a §6b confirmation decision.
- The adapter MUST perform provider JSON mapping and strict structural schema
  validation. Approval is a separate step after the extraction call: the
  Application MUST resolve local references, create stable IDs, and approve the
  candidate item by item (§6); the resulting WorldState MUST satisfy all Domain
  invariants. Model and schema failures MUST return a typed error.
- Initial extraction MUST produce empty rules and goals. Knowledge from the
  opening counts from turn 1. Visibility MUST NOT be treated as an implemented UI
  access policy.
- A failed part is retried once, as in a turn. If it fails again, there is no
  proposal. Initial extraction MUST NOT persist any result. The
  initial orchestration MAY return StoryState and WorldState only after both
  task-specific operations have succeeded.

## 6a-2. Seed reconciliation

- With player control and exactly one caller-provided controllable-character
  seed, the Application MUST reconcile that seed with the approved initial
  WorldState after §6a approval and before the proposal is cached (§6b), so the
  caller's character always exists in the proposal under the caller's name. In
  first- and second-person narration the model usually names the narrator only
  by pronoun and never by the caller's name.
- Reconciliation MUST be deterministic and MUST NOT call a model. It is its own
  operation and the workflow decides by policy when it runs (root rule 4).
  Director control and a missing seed are left untouched.
- The seed is matched in this order: (1) a character whose label or alias equals
  the seed name (case-insensitive) is kept and takes the seed description when
  that is not blank; (2) in first- and second-person narration, a character
  labelled with a narrator pronoun (`Ich`, `Du`, `I`, `You`, `Me`) is merged: it
  takes the seed name, the seed description when not blank, and its former
  label as an alias, and keeps its links and facts; (3) otherwise the seed
  becomes a new character. The caller removes a resulting duplicate at
  confirmation.
- In all three cases a profile field the seed fills replaces the extracted one;
  an empty field of the seed keeps it.
- A reconciled or created character MUST carry the neutral actor role. It
  becomes the player only through the §6b confirmation. The result MUST satisfy
  all Domain invariants; a violation returns a typed failure.
- Reconciliation MUST run regardless of the world-tracking switch, which only
  affects turns (§6c).

## 6b. Run-proposal confirmation

- The complete result of Story initialization and initial WorldState
  extraction MUST be held as a transient, caller-owned proposal before any
  GameRun is persisted. Generating a proposal MUST NOT create a GameRun,
  GameRunMember, or canonical GameState.
- A proposal MUST be addressable only by its own caller (issuer/subject). It
  MAY expire after a bounded time. An unknown, expired, or not-owned proposal
  MUST be rejected with the same typed failure a caller cannot distinguish
  from "never existed", so a proposal's existence is not observable by anyone
  but its owner.
- Confirming a proposal is the one point where the caller assigns the player
  or non-player role per extracted character, and may exclude any extracted
  character or item from the resulting world. Confirmation MUST NOT accept
  arbitrary caller-supplied WorldState content: it MAY only select and role-
  assign among what the cached proposal already contains, except that the
  caller MAY edit the description and the profile of a character in it and the
  title, description, and stages of its main quest.
- Confirmation turns the proposed main quest into one open main `Goal` that
  belongs to every character confirmed as player, or to no character when there
  is none. The caller MUST NOT add a main quest the proposal does not contain.
- Dropping a character or item at confirmation MUST also drop every link and
  fact that referenced it, so confirmation can never produce the same class of
  dangling-reference failure Initial extraction guards against. Confirmation
  MUST still enforce "exactly one confirmed player-character" for player
  control and "zero or more" for director control before persistence.
  Dropping a character MUST also drop its knowledge. The visibility of a secret
  fact is derived again from the confirmed roles.
- Only a successful confirmation MAY persist a GameRun; it MUST do so exactly
  as the existing DRAFT-at-revision-one contract already requires. The
  proposal MUST be discarded once successfully confirmed.

## 6c. Disabled world tracking on turns (provisional)

This exception exists for weak local models and MUST be removed once
Extraction runs reliably with them. It applies only while world tracking is
disabled; with world tracking enabled (the default) every other rule of this
scope remains binding unchanged.

- A single, global setting MAY disable world tracking. Only an admin MAY
  change it. It MUST be read anew for every turn, so a change takes effect with
  the next one, also in running games.
- The switch MUST NOT affect Story initialization: initial Extraction, its
  approval, and seed reconciliation (§6a, §6a-2) always run, so every game
  starts with a world. If initial Extraction fails, there is no proposal.
- The decision whether Extraction runs MUST be an explicit policy at workflow
  level (root rule 4), not a choice of the composition root.
- While disabled, a turn MUST NOT invoke turn Extraction or change approval.
  It commits an empty change set through the regular revision-checked commit
  path (root rule 5). Story summaries continue unchanged.
- Domain invariants are never relaxed: every committed turn still passes full
  Domain validation.
- Re-enabling world tracking MUST NOT reconstruct missed changes. Extraction
  resumes against the existing, possibly incomplete WorldState.

## 6d. Main quest

- Quests are an option of the run (`GameConfiguration.quests_enabled`), chosen
  by the player and changeable during the game. While they are disabled, no
  model call MAY be asked for a main quest or for the end of one, and no goal
  MAY enter a story request. Stored goals stay unchanged.
- Whether the narration ends the open main quest MUST be asked in a call of its
  own, with its own port and prompt task and the model of turn Extraction. It
  receives the narration and the open main quest with its stages and what is
  already counted, never the player's input or the WorldState.
- A goal has one to three stages, each with a text and a target count from one
  to five. One stage with the target one is the normal case. A larger target or
  a further stage is proposed only when the quest itself demands several
  things; steps on the way to it are not stages.
- The check MAY name what the narration newly completes: the stage, a short
  name, and a quote. It MAY answer failed with a quote. It never decides that a
  quest is completed: the Application counts, and a quest is completed exactly
  when every stage has reached its target. A missing mention never ends a
  quest.
- A turn MUST NOT ask for a next main quest. A main quest is
  proposed by one operation with a call of its own and the story model: at game
  start after the opening, and during the game only when the user asks for one.
  It derives the quest from the initial prompt, the summaries, the recent turns,
  and the latest narration. A failed call at game start MUST NOT fail the
  proposal.
- The answer of the check is a candidate (§6) and enters canonical state only
  through the shared approval (scope `story-turn`, rule 4). A proposed next quest
  is transient and becomes a canonical `Goal` only when the user starts it (scope
  `story-turn`, rule 9).
- While world tracking is disabled (§6c), neither call runs during the game.
  The proposal at game start is not affected.

## 6e. Tidying the world

- What no longer matters MUST be asked in a call of its own, with its own port
  and prompt task and the model of turn Extraction. It runs only in a turn whose
  summary is due, only with world tracking enabled, and only when there are
  older entries to judge. It receives those facts and items, the open main
  quest, the latest summaries, and the narrations since the last summary, never
  the player's input. The answer is a candidate (§6). A failed call MUST NOT
  fail the turn and is not repeated.

## 7. Extensibility without a universal model service

- Shared generation infrastructure MUST NOT assume that every success value is
  text or JSON. A later image-generation capability MAY define its own typed
  request, success value, error family, and port while reusing suitable generic
  generation-call building blocks.
- Future modality support MUST NOT weaken the task-specific port requirement or
  force text, structured Extraction, and binary/image workflows through an
  untyped universal interface.

## 8. Verification

- Model-port tests MUST prove that raw provider response objects and exceptions
  do not cross into Application code.
- Adapter tests MUST cover request mapping, success normalization, empty and
  malformed output, and every provider-error category that affects workflow
  decisions.
- Application tests MUST prove that prompt-context selection and
  domain-specific prompt composition remain outside adapters.
- Extraction workflow tests MUST cover structural failure, semantic rejection,
  cross-result aggregation where used, and the absence of partial canonical
  state writes.
- Story-initialization tests MUST cover every supported perspective/control
  combination, omitted, single, and excess player-character seeds, and the absence
  of a model call after configuration rejection.
- Initial-Extraction tests MUST cover empty candidate collections, characters
  in every supported perspective coming back with the neutral actor role,
  dropping of items with duplicate or unknown local references, of items
  violating a Domain invariant, and of contradicting items, with the rest
  approved, empty rules and goals, knowledge from turn 1, and scene references that are
  unknown, duplicated, or point at a non-location, each dropped.
- Turn-approval tests MUST cover that a new character created by a turn gets
  the neutral actor role (so it can possess a new item in the same proposal)
  and that new entities of other kinds get no actor role. They MUST also cover
  dropping a single invalid item with the rest approved, dependents of a
  dropped new entity, a move and an item handover or put-down as a pair,
  contradicting items, an invalid scene
  keeping the previous scene, an entirely invalid proposal yielding an empty
  change set, and that dropped items are logged without model text.
- Seed-reconciliation tests MUST cover the three match cases (name or alias
  match, narrator-pronoun merge keeping links and facts, new character), the
  narrator merge only in first and second person, no change for director
  control or without a seed, the neutral actor role, and that the workflow runs
  it after approval.
- Run-proposal-confirmation tests MUST cover role assignment per confirmed
  character, cascading removal of dependent links and facts, the "exactly one
  confirmed player-character" invariant for player control, rejection of an
  unknown/expired/not-owned proposal without distinguishing the three, and
  that only a successful confirmation persists a GameRun and discards the
  proposal.
- Main-quest tests MUST cover an opening without a main quest, the owners after
  confirmation in player and director control, that a run with disabled quests
  asks for none, an end without a quote, that a turn asks for no next quest, the
  proposal of the next quest, that a failed call keeps the turn and the goals,
  that an entry without a quote, for an unknown or full stage, or with a name
  already counted is dropped, and that a quest is completed only when every
  stage has reached its target.
- Disabled-world-tracking tests MUST cover that turn Extraction is not invoked
  and that a turn still commits a new revision.
- Architecture tests MUST enforce inward dependency direction for model ports,
  adapters, provider clients, and composition.
