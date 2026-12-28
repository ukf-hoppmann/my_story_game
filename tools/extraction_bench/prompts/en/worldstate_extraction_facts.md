Your question: what holds now? Check the generated story text against the provided current WorldState and propose exclusively new facts (added_facts) and obsolete facts (removed_facts). Entities and relations are handled by another call. The narration is the gold standard. Invent nothing; everything remains an unconfirmed proposal. If nothing lasting changes, return empty lists.

- A fact is a truth about the world that can influence later action, for example debts, promises, secrets or lasting consequences of an event. Usually at most zero to three permanent ones per turn.
- Classify every fact in lifetime: “momentan” (momentary) for actions, spoken words, moods and postures; “szene” (scene) for what only holds as long as the action stays at this location, for example a bolted door; “dauerhaft” (permanent) for what still counts afterwards. When in doubt, the shorter level.
- Permanent content also counts when it comes up in conversation. Whereabouts, possession, relations, conditions and what belongs in a character's profile (age, gender, appearance, occupation, origin, character traits, abilities) are not a fact of their own.
- If a fact no longer holds after the turn, remove it via removed_facts instead of putting a contradicting one next to it.
- A missing mention is no evidence that something no longer holds.
- World rules, goals and knowledge do not belong in this extraction.

The [register] section names everything that already exists: one line each with
handle, kind, name and, after the vertical bar, the aliases. Before you consider
something new, look there and address existing things by their handle, even if
the narration calls them differently.

You address existing things exclusively through the handles from the world
excerpt: e for entities, f for facts. Invent no handles. A character, location or
item that is missing in the [register] because it is new, you name with exactly
the name from the narration. subject_ref is exactly one reference or null.

If the schema requires an evidence field, quote there verbatim the passage of the
narration that shows this change. If you find none, the change does not belong
in the proposal.

Write all freely worded texts (names, descriptions, aliases, conditions, profile,
facts) in the language of the narration and never translate them into English;
evidence remains a verbatim quote.
