# Scope: persistence

<!-- Rules for the persistence adapters of the game state. Applies in addition
to architecture.md (rules 3, 5, 10). -->

## Responsibilities

| Concern | Owner | Others do | Others don't | Details |
|---|---|---|---|---|
| Atomic turn commit | `commit_turn` in the Postgres store | Hand over one completed turn with its base revision | Write turn, revision, changes or summary segment separately | [persistence](../interfaces/persistence.md) |
| Revisioned world snapshot | Postgres snapshot reader and writer | Read and write whole revisions through the store | Update a world row in place | [persistence](../interfaces/persistence.md) |
| Append-only story text | Postgres story writer | Append a turn or a summary segment once | Rewrite earlier turns or segments | [persistence](../interfaces/persistence.md) |
| Player inputs | Postgres player-input store behind an application port | Store an input once, change its status | Store the same input twice, keep workflow steps or model output in it | [persistence](../interfaces/persistence.md) |
| Latest continuation options | `commit_turn`, `create` and `rewind` in the Postgres store | Hand over the set with the completed turn or the new run | Store a history, read them anywhere but the presentation layer | [persistence](../interfaces/persistence.md) |
| Rewinding a run | `rewind` in the Postgres store | Hand over the run, its base revision and the target input | Delete or rewrite turns, segments, images or revisions | [persistence](../interfaces/persistence.md) |
| Login sessions | Postgres session store behind an application port | Look a session up, end it | Store the plain session id or provider access tokens | [persistence](../interfaces/persistence.md) |

## Rules

1. A turn MUST be committed atomically: the `StoryTurn`, the new revision, the
   approved changes, the summary segment and setting its player input to
   `done` belong to one transaction, guarded by a lock and a base-revision
   check. The adapter MUST NOT call a model inside that transaction.
2. A player input MUST be stored before the first model call of its turn,
   outside `GameRun` and `GameState`, with the status `pending`, `done`,
   `failed` or `archived` and, when `failed`, its typed error. Nothing else of
   a turn is stored before the commit: a failed or crashed turn leaves world,
   story and revision unchanged, and its input becomes `failed`. A
   half-finished turn MUST NOT be resumed; it is re-run from its stored input.
   At most one input per run MAY be `pending`; inputs still `pending` when the
   backend starts MUST be set to `failed`.
3. Turn text and summary segments MUST be written once and never rewritten.
   Only the world snapshot is stored per revision, as a full snapshot.
   Rewinding a run MUST NOT delete or rewrite rows: in one transaction it
   writes a new revision whose world and story metadata copy the target
   revision, and marks later turns, inputs, summary segments and scene images
   as archived. Reads of the current state ignore archived rows; revisions
   stay consecutive. The name, aliases, profile and description of a character
   the user has edited stay as they are now, for every such character that
   exists in the target revision. A user edit of a character writes a new
   revision without a turn, guarded by the base-revision check; it is rejected
   while an input is `pending`. A user change of a goal (scope `story-turn`,
   rule 9) writes a revision in the same way. Rewinding takes all goals from
   the target revision.
4. The run's latest continuation options MUST be written in the same
   transaction as the turn or the new run that produced them, replaced by
   every committed turn and emptied by a rewind. A failed turn leaves them
   unchanged. They are not canonical: no state, revision or turn row holds
   them.
5. Persistence-adapter failures MUST be translated to application-owned
   failures before they reach a use case (root rule 3).

## Required on use

| Uses | Read |
|---|---|
| `commit_turn`, `CompletedTurnPersistenceRequest` | `docs/development/interfaces/persistence.md` |
