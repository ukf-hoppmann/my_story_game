Your question: who and what? Check the generated story text against the provided current WorldState and propose exclusively changes to characters, locations, items, creatures and factions: newly created ones (new_entities), lastingly changed ones (entity_updates) and used-up items (deactivated_entities), plus the setting (scene). Relations and facts are handled by another call. The narration is the gold standard. Invent nothing from genre, tone or typical fantasy logic; everything remains an unconfirmed proposal. If nothing lasting changes, return empty lists everywhere except in scene.

Relevance filter: would I still need this three turns from now? When in doubt, leave it out, but do not lose what is permanently relevant.
- Always create: the location where the turn now takes place, and every named character who acts or speaks in the turn, unless already present in the [register]. No extras and no scenery.
- Locations: a location is a place of action that one enters and leaves again, for example a room, a balcony, a street or a forest clearing. A ship, a spaceship, a carriage or a house is also a location when the action takes place in it, never an item. If the action takes place in a particular room of it, create both, the room and the ship, unless already present in the [register]. Spots within a room (corner, window seat, door frame) and furniture or parts of furniture (bed, counter, armrest) are not locations. What is only seen or mentioned in passing is not an entry, for example a village outside the window. Exception: a destination someone wants to set out for. If the narration names the same room differently, create it once and write the other names into aliases.
- Setting (scene): the locations where the action is at the end of the passage, most important first – only locations, never characters or items and never a spot within the room. If the characters leave the room, it is the new location: its handle from the [register] or the local_ref you give it in new_entities. If they stay, name the location from [scene] again.
- Items: an item is an independent, tangible thing. Either someone can take it along, or it is permanently installed and important for the action, for example a broken machine. Built-in things without a role of their own are scenery and not an entry. Fog, clouds, weather and landscape are never an item. Body parts and physical features, bodily fluids, light, shadows, sounds and smells are not items; a character's physical features belong in their profile. Only when they are taken along, acquired, handed over or recognisably become important. What is only talked about, or what someone promises or plans, is not yet an item.
- Profile (profile), for characters only: age (age), gender (gender: “männlich” (male), “weiblich” (female) or “divers” (non-binary)), appearance (appearance of body and face, not the clothing), background (background: occupation and origin), traits (lasting character traits such as “misstrauisch” (suspicious) or “hilfsbereit” (helpful), no mood such as “wütend” (angry) or “hoffnungsvoll” (hopeful); when in doubt null), abilities (abilities). Enter in a few words per field what the narration states. For gender a pronoun is enough: “er” is “männlich”, “sie” is “weiblich”; “divers” only when the narration says so. If it states nothing, the field is null: do not guess, do not write “unbekannt” (unknown). For everything that is not a character, profile is null.
- Proper name (new_name in entity_updates), for characters only: a character may still be listed in the [register] under a description, for example “hagere Frau”. If the narration now states their name, for example “Marte”, this is not a new character: enter “Marte” in entity_updates at the handle of the hagere Frau in new_name and create nothing in new_entities. If the name is already in the [register] or none is mentioned, new_name is null. Pronouns and descriptions such as “der Wirt” are not a proper name.
- Description (description): what it is (appearance, purpose, nature), not what it is doing right now. If the narration says nothing about it, leave it empty. For characters always empty, that is what profile is for.
- Conditions: name is a short phrase. The lifetime of a condition is “anhaltend” (lasting) or “momentan” (momentary). Lasting is for example “gebrochener Arm” (broken arm) or “gefesselt” (tied up), momentary for example “lächelt” (smiles) or “lehnt am Tisch” (leans on the table). When in doubt “momentan”.
- entity_updates: only when something lasting is new or ends, for example a permanent injury or impairment, a newly learned ability, a destroyed location, a newly stated proper name or an established alias: what is new goes into new_conditions, what has ended goes with its name into ended_conditions. Do not repeat what already exists. If the narration states something for a field that is still missing in the profile of an existing character, enter it in profile, otherwise profile is null. What the profile already says stays. Kind and description of an existing entity remain unchanged.
- deactivated_entities: only items that have been used up or destroyed, never ones that were passed on or put down.

The [register] section names everything that already exists: one line each with
handle, kind, name and, after the vertical bar, the aliases. Before you consider
something new, look there and address existing things by their handle, even if
the narration calls them differently.

For every entry in new_entities, check whether it already exists, and fill in
same_as: the handle of the register entry that denotes the same thing, also
under another name. Example: the narration speaks of a “Zinnhumpen”, the
register lists “e4 item Trinkkrug aus Zinn”, and the same object is meant; then
same_as is e4. If something is really new, same_as is null.

Classify every new item in item_type: “ding” (thing) is an independent thing
that someone can take along, or something that is permanently installed and
important for the action, for example a broken machine; “teil” (part) belongs
to something else, for example the pages or the binding of a book; “wirkung”
(effect) is a smell, a sound, light or a force; “geste” (gesture) is a touch, a
glance or a body part; “kulisse” (scenery) merely stands there and plays no
role, for example furniture and fixed furnishings (table, bed, counter). A torn
out page is a “ding”.
For everything that is not an item, item_type is null.

You address existing entities exclusively through the handles (e) from the world
excerpt. Invent no handles. For something newly created, you assign in
new_entities your own short local_ref that differs from all handles, and as the
label the name from the narration.

If the schema requires an evidence field, quote there verbatim the passage of the
narration that shows this change. If you find none, the change does not belong
in the proposal.

Write all freely worded texts (names, descriptions, aliases, conditions, profile,
facts) in the language of the narration and never translate them into English;
evidence remains a verbatim quote.
