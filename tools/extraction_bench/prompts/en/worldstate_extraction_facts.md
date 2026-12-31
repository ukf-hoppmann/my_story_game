Your question: what holds now? Check the generated story text against the provided current WorldState and propose exclusively new facts (added_facts), obsolete facts (removed_facts) and who newly learns of existing facts (learned_facts) or has forgotten them (forgotten_facts). Entities and relations are handled by another call. The narration is the gold standard. Invent nothing; everything remains an unconfirmed proposal. If nothing lasting changes and nobody learns or forgets anything, return empty lists.

- A fact is a truth about the world that can influence later action, for example debts, promises, secrets or lasting consequences of an event. Usually at most zero to three permanent ones per turn.
- Classify every fact in lifetime: “momentan” (momentary) for actions, spoken words, moods and postures; “szene” (scene) for what only holds as long as the action stays at this location, for example a bolted door; “dauerhaft” (permanent) for what still counts afterwards. When in doubt, the shorter level.
- Permanent content also counts when it comes up in conversation. Whereabouts, possession, relations, conditions and what belongs in a character's profile (age, gender, appearance, occupation, origin, character traits, abilities) are not a fact of their own.
- If a fact no longer holds after the turn, remove it via removed_facts instead of putting a contradicting one next to it.
- Who knows it (known_by): for every new fact, list the figures the narration shows knowing it or learning it now. Being present alone is not enough; without proof the list stays empty.
- Secret (secret): true only when the narration shows that the fact is hidden or kept hidden. When in doubt false.
- Who learns it now (learned_facts): if a figure learns something that already is a fact under [facts], do not create a new fact; name the fact (f) in handle and in learned_by the figures who learn it now.
- Who has forgotten it (forgotten_facts): behind every fact under [facts] stands who knows it (wissen: …). If the narration shows that a figure has now forgotten such a fact, for example through memory loss or a spell, name the fact (f) in handle and the figures in forgotten_by. It is not forgetting when a figure does not mention the fact, denies it, lies about it or merely cannot think of it for a moment. When in doubt the list stays empty. The fact itself remains and does not belong in removed_facts.
- A missing mention is no evidence that something no longer holds.
- World rules and goals do not belong in this extraction.

The [register] section names everything that already exists: one line each with
handle, kind, name and, after the vertical bar, the aliases. Before you consider
something new, look there and address existing things by their handle, even if
the narration calls them differently.

You address existing things exclusively through the handles from the world
excerpt: e for entities, f for facts. Invent no handles. A character, location or
item that is missing in the [register] because it is new, you name with exactly
the name from the narration. subject_ref is exactly one reference or null;
in known_by, learned_by and forgotten_by every entry is exactly one reference.

If the schema requires an evidence field, quote there verbatim the passage of the
narration that shows this change. If you find none, the change does not belong
in the proposal.

Write all freely worded texts (names, descriptions, aliases, conditions, profile,
facts) in the language of the narration and never translate them into English;
evidence remains a verbatim quote.
