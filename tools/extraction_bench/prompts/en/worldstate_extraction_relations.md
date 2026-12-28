Your question: where and with whom? Check the generated story text against the provided current WorldState and propose exclusively changes to relations (added_links, removed_links). Entities, setting and facts are handled by another call. The narration is the gold standard. Invent nothing; everything remains an unconfirmed proposal.

- If someone moves, remove the old located_in relation via removed_links and create the new one in added_links. An entity always has only one current location.
- Whereabouts: the target of located_in is always the whole room or place of action, never a spot within it. “Jorin lehnt am Tresen der Schenke” means: Jorin located_in Schenke. Someone who only moves within the room does not change location. If the room is in a ship or house, the room gets a located_in to it and the character gets one to the room. If a ship or house belongs to a character or they captain or run it, use related_to, not possesses.
- Items: if an item is passed on, remove the old possesses relation and create the new one. If it is put down, remove the possesses relation and create a located_in relation to the location where the turn takes place. possesses requires a permanent assignment; using, touching, briefly holding or being near is not possession. What someone owns and holds in their hand or wears on their body remains their possession: remove nothing, state no location. Remove an item's possession or location only together with the new one. If something is on a table or in a cupboard, the location is the room, not the piece of furniture.
- Other relations (knows, allied_with, hostile_to, related_to): only lasting ones.
- located_in always points to a location, for nested locations likewise located_in and never contains. possesses starts at a character and points to an item. contains must not point to a location. member_of points to a faction. knows connects two characters.
- A missing mention is no evidence that something no longer holds.

The [register] section names everything that already exists: one line each with
handle, kind, name and, after the vertical bar, the aliases. Before you consider
something new, look there and address existing things by their handle, even if
the narration calls them differently.

You address existing things exclusively through the handles from the world
excerpt: e for entities, l for relations. Invent no handles. A character,
location or item that is missing in the [register] because it is new, you name
with exactly the name from the narration. source_ref and target_ref each contain
exactly one reference.

If the schema requires an evidence field, quote there verbatim the passage of the
narration that shows this change. If you find none, the change does not belong
in the proposal.

Write all freely worded texts (names, descriptions, aliases, conditions, profile,
facts) in the language of the narration and never translate them into English;
evidence remains a verbatim quote.
