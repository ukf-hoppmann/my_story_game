# Scope: story-turn

<!-- Rules for the story-turn workflow: context selection, turn extraction,
change approval, summary, and the hand-over to the atomic commit. Applies in
addition to architecture.md and architecture/llm-integration.md. -->

## Responsibilities

| Concern | Owner | Others do | Others don't | Details |
|---|---|---|---|---|
| Story context of a turn | Application (`story_turn_context` and its `select_*` steps) | Use the selected context to build the prompt | Filter the context by visibility, select context in an adapter | [catalog-application](../interfaces/catalog-application.md) |
| Turn proposal approval | `ApproveWorldChanges` (shared), used by `ApproveStoryTurnChanges` and `ApproveInitialWorld` | Pass every extraction variant through it | Approve or write state anywhere else | [llm-integration](../interfaces/llm-integration.md) |
| Turn order and summary | `PlayStoryTurn` | Call it as the one workflow of a turn | Reorder or split a turn across callers | [llm-integration](../interfaces/llm-integration.md) |
| Atomic turn commit | Persistence adapter behind the application port | Hand over one completed turn | Commit parts of a turn separately | [persistence](../interfaces/persistence.md) |
| Turn submission and background run | Application operations for submitting and re-running a turn | Submit an input, poll its status | Run a turn inside an HTTP request, store an input twice | [persistence](../interfaces/persistence.md) |

## Rules

1. Context selection MUST NOT filter by `Visibility`. A `director_only` fact
   enters the story prompt like any other, because the model has to be able to
   steer towards what the player does not know yet. Visibility is a
   concern of the prose and of UI read paths, not of context selection.
2. Context selection MUST be a deterministic pipeline without a model call:
   always-included frame, mentioned entities, scene locations, one-hop
   expansion, referenced facts and knowledge, then a budget by counts. Every
   open goal belongs to the always-included frame; an ended goal is never
   selected, and no goal at all while quests are disabled for the run.
   When the budget trims anything it MUST set the `truncated` flag and MUST
   drop what points at a trimmed entity. A token budget is a concern of the
   later request projection, not of selection.
3. Turn Extraction MUST NOT receive the player's input. The narration is the
   source of truth for what happened, not what the player attempted. Turn
   Extraction gets its own excerpt, selected after the narration, from the
   narration alone and without a model call: every active entity at least with
   handle, kind, label and aliases; full details only for what the narration
   names, the player character, the scene and their direct neighbours. When a
   limit leaves something out, `truncated` is set.
4. World-change approval is one funnel (`ApproveWorldChanges`) shared by every
   turn extraction variant and by the initial extraction at game start. It
   resolves handles and local references, orders removals before additions,
   and checks the Domain invariants item by item before anything is written.
   - **Dependents and pairs:** An item that cannot be resolved or violates an
     invariant is dropped together with everything that depends on it (links,
     facts and scene entries of a dropped new entity). A move (removing the
     old `located_in` and adding the new one) is kept or dropped as a pair.
     When two items of the same proposal contradict each other, both are
     dropped, except for two whereabouts of the same item (below). The
     `located_in` of a character
     or creature is removed only together with an approved new one. When the
     proposal removes it without a resolvable new place, the main scene
     location of the proposal becomes the new one, if that is a different
     place. The deactivation of an item is dropped when the same proposal
     updates or links that item with something that can itself be stored.
   - **Whereabouts of items:** An item has one whereabouts: an owner
     (`possesses`), a place (`located_in`) or a container (`contains`). The old
     one is removed only together with a usable new one; otherwise it stays. Of
     several owners or places in one proposal the last usable one counts, and an
     owner outweighs a place. A new owner replaces the old owner or place even
     when the proposal does not remove it; a new place ends an ownership only
     when the proposal removes it. An item put on or into another item takes over
     the whereabouts of that item, else the main scene location. A new item
     without a usable whereabouts is placed at the main scene location.
   - **Existing entities:** A new entity that names an existing active one, or
     an earlier new one of the same proposal, of the same kind is not created:
     everything referring to it is redirected to that entity, and its other
     names are added as aliases. Names compare by label or alias, ignoring
     case and, for characters, an addition in parentheses; character and
     creature count as the same kind. The same applies when the proposal marks
     the new entity with the handle of an existing active one of the same
     kind. An item whose deactivation in the same proposal is approved does
     not count as existing. An item matched by name is redirected only if the
     existing one is not possessed by someone else. A redirect is reported
     like a dropped item.
   - **What is not stored:** A new fact or condition the extraction classifies
     as momentary is dropped. A new fact or link that equals one still active
     after the turn is dropped. A new item that, by a fixed word list, is only
     a body part or gesture of a character is dropped. A new item that the
     extraction classifies as not a thing of its own (a part of something, an
     effect, a gesture, scenery) is dropped, unless it is redirected to an
     existing entity. A new item without a usable whereabouts that the narration
     only mentions in direct speech is dropped. A turn never changes the description of an existing
     entity; it adds or ends single conditions. A turn MAY fill an empty field
     of a character's profile with what the narration states; it never changes
     a filled one. A turn MAY give an existing character its proper name once;
     the former label stays as an alias, and any further name only becomes an
     alias. The description of a character comes only from the user;
     one that an extraction proposes for a character is not stored. A condition
     equals one the entity already has also when only one of the two names
     carries an addition in parentheses. A handle inside a text to be stored is
     replaced by the name of its entity.
   - **Scene:** When the previous main scene location is no longer among the
     approved scene locations, every scene fact that was active before the
     turn is marked inactive by a fixed policy without a model call; facts
     added in the same turn stay. If the scene is dropped, the previous scene
     stays. On such a change every item without an owner whose place was in the
     scene before the turn and no longer is, is marked inactive by a fixed
     policy, with what only it contains. A later new item that carries the name
     of an inactive item is not created when the place of that item is in the
     scene before or after the turn, or, for a tidied item, its owner is: the
     inactive item becomes active again. An item the narration used up or
     destroyed never comes back. Every inactive item stores why it left.
     This is reported like a redirect.
   - **Knowledge:** Who knows a fact is approved entry by entry after the other
     changes; an unusable entry is dropped and the fact stays. Knowledge of a
     new fact that equals an active one goes to that one. A character that
     already knows a fact keeps its entry. The visibility of a secret fact is
     derived without a model call from who knows it; a public fact stays public.
     A character that forgets a fact keeps its entry, marked with the turn; from
     then on the entry does not count as knowledge and is in no prompt input.
     Learning the fact again makes the entry count from that turn. When one
     proposal lets a character both learn and forget the same fact, both are
     dropped.
   - **Tidying:** Facts and items the tidying call names as no longer relevant
     are marked inactive after the other changes. Every fact and entity stores
     since which turn it is active. Entries within a fixed grace period, scene
     facts, items that hold something, and whatever the same turn uses are not
     tidied by a fixed policy, which also limits how many leave per turn. The
     other rules on what leaves the world apply regardless. Characters, places,
     links, goals, and rules are never tidied.
   - **Goals:** A turn MAY count what the narration completes for a stage of the
     open main quest, at most one entry per stage. An entry without a quote, for
     an unknown or full stage, or with a name already counted in that stage is
     dropped. The quest is completed when every stage has reached its target. A
     turn MAY end the open main quest as failed; an end without a quote, or of a
     quest the same turn completes, is dropped. It never adds a goal and never
     changes the title, the description, or the texts and targets of the stages
     of one. Only the user abandons or reopens a goal, changes its stages,
     removes a counted entry, or starts a new main quest (rule 9).
   - **Reporting:** Every dropped item is reported with area, position and
     invariant code, free of model text; its text goes only to the content
     log. Every item cleaned without being dropped is reported the same way.
   - Everything else is approved; there is no threshold.
5. A failed summary MUST NOT abort or discard the turn. It is reported as a
   transient `summary_failure` next to the committed turn. The same holds for a
   failed main-quest call: it is tried a second time, then the goals stay as
   they are and the failure is logged.
6. All model calls of a turn (story, extraction, main quest, tidying, summary) MUST
   complete before the commit. The commit is one call to the persistence port
   (see scope `persistence`).
7. A turn is submitted by storing its player input and runs in the
   background. The caller gets the input id at once and reads the input's
   status (`pending`, `done`, `failed`) by that id; a model timeout is
   reported as its own error kind with the configured limit. An input MAY have
   no text: the player lets the story continue. It is stored, run, re-run and
   committed like any other input. Its story request carries the continuation
   instruction of the prompt package instead of a player input; the player's
   character may do small things that follow from the scene, but makes no
   decision.
8. A turn is re-run only from a stored input ("Ab hier neu erzählen"). An
   unchanged input is set back to `pending` and never stored a second time; a
   changed text archives the old input and stores the new one in its place.
   Before the re-run the run is rewound to the revision before that input
   (scope `persistence`, rule 3). Rewinding is allowed only in runs with
   exactly one member and while no input of the run is `pending`.
9. Outside a turn the user MAY abandon an open goal, reopen an ended one,
   change the stages of an open one or remove an entry counted for it, and have
   the model check the open main quest again. A change writes a new
   revision without a turn, guarded by the base-revision check, and is rejected
   while an input is `pending`. The repeated check reads the turns since the
   quest began, at most the latest 20, and its answer passes the approval of
   rule 4, where it MAY count several entries per stage. A change of stages
   that would complete the goal is rejected. Reopening a completed goal removes
   the entry counted last. While no main quest is open, the user MAY have the
   model propose the next one (scope `llm-integration`, §6d) and start it, with
   its title, description, and stages edited or not. The proposal is not stored.
   The started quest belongs to the player characters and begins with the latest
   turn. Reopening and starting a main quest are rejected while another one is
   open. All of this is rejected while quests are disabled for the run.
