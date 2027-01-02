import { useState } from "react";
import { useEditCharacterMutation } from "../../api/apiSlice";
import type { CharacterProfile, WorldEntity } from "../../api/types";
import { profileTexts } from "../../components/CharacterProfile/characterProfile";
import { aliasLines, suggestedAliasText, withFormerName } from "./characterNames";

/** What editing a character needs from the screen; without it the view is read-only. */
export interface CharacterEditing {
  runId: string;
  revision: number;
  turnRunning: boolean;
  onConflict: () => void;
}

type Draft = Partial<CharacterProfile & { description: string; name: string; aliases: string }>;

/** The draft of one character and its saving. `onSaved` runs once the change is
 *  stored; a refusal keeps the draft and reloads through `onConflict`. */
export function useCharacterEditor({
  entity,
  editing,
  onSaved,
}: {
  entity: WorldEntity;
  editing: CharacterEditing;
  onSaved: () => void;
}) {
  const [editCharacter, editState] = useEditCharacterMutation();
  // Only what the user touched: a turn that ends meanwhile may have filled
  // another field, and saving must not empty it again.
  const [draft, setDraft] = useState<Draft>({});
  const { name: draftName, aliases: draftAliases, ...texts } = draft;
  const { description, ...profile } = { description: entity.description, ...profileTexts(entity.profile), ...texts };
  const name = draftName ?? entity.label;
  const renamed = draftName !== undefined && name.trim() !== entity.label;
  const aliases = draftAliases ?? suggestedAliasText(entity.label, entity.aliases, renamed);
  const changed = Object.keys(draft).length > 0;

  function setName(value: string) {
    const aliasesCameFirst = draftName === undefined && draftAliases !== undefined;
    setDraft({
      ...draft,
      name: value,
      ...(aliasesCameFirst && { aliases: withFormerName(entity.label, draftAliases) }),
    });
  }

  /** Changes a field other than the name. */
  function setField(field: Exclude<keyof Draft, "name">, value: string) {
    setDraft({ ...draft, [field]: value });
  }

  async function save() {
    const result = await editCharacter({
      runId: editing.runId,
      entityId: entity.id,
      payload: {
        base_revision: editing.revision,
        ...(renamed && { name: name.trim() }),
        ...((renamed || draftAliases !== undefined) && { aliases: aliasLines(aliases) }),
        description,
        profile,
      },
    });
    if ("error" in result) {
      editing.onConflict();
    } else {
      onSaved();
    }
  }

  return {
    name,
    aliases,
    description,
    profile,
    /** Something was typed that is not stored yet. */
    changed,
    canSave: changed && Boolean(name.trim()) && !editing.turnRunning && !editState.isLoading,
    saveError: editState.error,
    setName,
    setField,
    save,
  };
}
