import { describe, expect, it } from "vitest";
import type { RunProposal } from "../../../../../src/api/types";
import { EMPTY_PROFILE } from "../../../../../src/components/CharacterProfile/characterProfile";
import wizardReducer, {
  buildConfirmRequest,
  buildProposeRequest,
  characterAdded,
  characterDescriptionEdited,
  characterFieldChanged,
  characterProfileChanged,
  characterProfileEdited,
  characterRemovalToggled,
  characterRemoved,
  characterRoleChanged,
  controlModeChanged,
  fieldChanged,
  hasCompleteMainQuest,
  hasPlayableCharacter,
  mainQuestEdited,
  mainQuestStagesEdited,
  isPlayerNameMissing,
  itemRemovalToggled,
  proposalReceived,
  questsToggled,
  stepChanged,
  wizardReset,
  type WizardState,
} from "../../../../../src/features/wizard/wizardSlice";

const initial = wizardReducer(undefined, { type: "@@INIT" });

const proposal: RunProposal = {
  proposal_id: "33333333-3333-3333-3333-333333333333",
  continuation: { narration: "Der Regen hatte die Spuren fast fortgespült.", options: [] },
  suggested_title: "Die Schatten von Auenfall",
  main_quest: null,
  suggested_player_entity_ids: ["char-1"],
  world: {
    entities: [
      { id: "char-1", kind: "character", label: "Elian", description: "", actor: null, conditions: [], aliases: [] },
      { id: "char-2", kind: "character", label: "Bran", description: "", actor: null, conditions: [], aliases: [] },
      { id: "item-1", kind: "item", label: "Laterne", description: "", actor: null, conditions: [], aliases: [] },
    ],
    links: [],
    facts: [],
    knowledge: [],
    rules: [],
    goals: [],
    scene_location_ids: [],
  },
};

describe("wizardSlice", () => {
  it("starts on the Welt step with one empty character draft", () => {
    expect(initial.step).toBe("welt");
    expect(initial.characters).toEqual([{ name: "", description: "", profile: EMPTY_PROFILE }]);
  });

  it("updates a text field via fieldChanged", () => {
    const state = wizardReducer(initial, fieldChanged({ field: "premise", value: "Ein Kurier verschwindet." }));

    expect(state.premise).toBe("Ein Kurier verschwindet.");
  });

  it("advances the step", () => {
    const state = wizardReducer(initial, stepChanged("figur"));

    expect(state.step).toBe("figur");
  });

  it("collapses to one character when switching to player mode", () => {
    let state = wizardReducer(initial, controlModeChanged("director"));
    state = wizardReducer(state, characterAdded());
    state = wizardReducer(
      state,
      characterFieldChanged({ index: 0, field: "name", value: "Elian" }),
    );
    expect(state.characters).toHaveLength(2);

    state = wizardReducer(state, controlModeChanged("player"));

    expect(state.characters).toEqual([{ name: "Elian", description: "", profile: EMPTY_PROFILE }]);
  });

  it("always keeps at least one character draft after removal", () => {
    const state = wizardReducer(initial, characterRemoved(0));

    expect(state.characters).toEqual([{ name: "", description: "", profile: EMPTY_PROFILE }]);
  });

  it("seeds decisions and run name when a proposal is received", () => {
    const withTitle = wizardReducer(initial, fieldChanged({ field: "title", value: "" }));
    const state = wizardReducer(withTitle, proposalReceived(proposal));

    expect(state.step).toBe("review");
    expect(state.runName).toBe("Die Schatten von Auenfall");
    expect(state.characterDecisions).toEqual({
      "char-1": { role: "player", removed: false },
      "char-2": { role: "npc", removed: false },
    });
    expect(state.itemDecisions).toEqual({ "item-1": { removed: false } });
  });

  it("prefers the user's own title over the suggested one", () => {
    const withTitle = wizardReducer(initial, fieldChanged({ field: "title", value: "Mein Titel" }));
    const state = wizardReducer(withTitle, proposalReceived(proposal));

    expect(state.runName).toBe("Mein Titel");
  });

  it("toggles a character's role and removal", () => {
    let state = wizardReducer(initial, proposalReceived(proposal));
    state = wizardReducer(state, characterRoleChanged({ entityId: "char-2", role: "player" }));
    state = wizardReducer(state, characterRemovalToggled("char-2"));

    expect(state.characterDecisions["char-2"]).toEqual({ role: "player", removed: true });
  });

  it("allows only one player in player mode and several in director mode", () => {
    const choose = (start: WizardState) => {
      const state = wizardReducer(start, proposalReceived(proposal));
      return wizardReducer(state, characterRoleChanged({ entityId: "char-2", role: "player" }));
    };

    expect(choose(initial).characterDecisions["char-1"].role).toBe("npc");
    expect(choose(initial).characterDecisions["char-2"].role).toBe("player");
    const director = wizardReducer(initial, controlModeChanged("director"));
    expect(choose(director).characterDecisions["char-1"].role).toBe("player");
  });

  it("preselects at most one player in player mode", () => {
    const state = wizardReducer(
      initial,
      proposalReceived({ ...proposal, suggested_player_entity_ids: ["char-1", "char-2"] }),
    );

    expect(state.characterDecisions["char-2"].role).toBe("npc");
  });

  it("asks for a name only when a player description would be lost", () => {
    expect(isPlayerNameMissing(initial)).toBe(false);
    const described = wizardReducer(
      initial,
      characterFieldChanged({ index: 0, field: "description", value: "Schüler" }),
    );
    expect(isPlayerNameMissing(described)).toBe(true);
    expect(isPlayerNameMissing(wizardReducer(described, controlModeChanged("director")))).toBe(false);
  });

  it("asks for a name when only the profile of the player is filled", () => {
    const profiled = wizardReducer(initial, characterProfileChanged({ index: 0, field: "age", value: "Mitte 30" }));

    expect(isPlayerNameMissing(profiled)).toBe(true);
  });

  it("toggles item removal", () => {
    let state = wizardReducer(initial, proposalReceived(proposal));
    state = wizardReducer(state, itemRemovalToggled("item-1"));

    expect(state.itemDecisions["item-1"]).toEqual({ removed: true });
  });

  it("resets to the initial state", () => {
    const changed = wizardReducer(initial, fieldChanged({ field: "premise", value: "Etwas" }));

    expect(wizardReducer(changed, wizardReset())).toEqual(initial);
  });
});

describe("buildProposeRequest", () => {
  const filled: WizardState = {
    ...initial,
    premise: "Ein Kurier verschwindet spurlos.",
    controlMode: "player",
    characters: [
      { name: "Elian", description: "Reisender", profile: EMPTY_PROFILE },
      { name: "", description: "wird ignoriert", profile: EMPTY_PROFILE },
    ],
    genre: "dark_fantasy",
    tone: "dark",
    proseStyle: "balanced",
    perspective: "third_person_limited",
    pacing: "balanced",
    length: "standard",
    playerAgency: "strict",
    consequence: "balanced",
    challenge: "balanced",
    contentProfile: "teen",
  };

  it("drops characters with an empty name and maps the profile fields", () => {
    expect(buildProposeRequest(filled)).toEqual({
      initial_prompt: "Ein Kurier verschwindet spurlos.",
      control_mode: "player",
      controllable_characters: [{ name: "Elian", description: "Reisender" }],
      language: "de",
      quests_enabled: true,
      prompt_profile: {
        genre: "dark_fantasy",
        tone: "dark",
        prose_style: "balanced",
        perspective: "third_person_limited",
        pacing: "balanced",
        length: "standard",
        player_agency: "strict",
        consequence: "balanced",
        challenge: "balanced",
        content_profile: "teen",
      },
    });
  });

  it("sends a filled profile in player mode only", () => {
    const profile = { ...EMPTY_PROFILE, age: "Mitte 30" };
    const profiled = { ...filled, characters: [{ name: "Elian", description: "", profile }] };

    expect(buildProposeRequest(profiled).controllable_characters).toEqual([{ name: "Elian", profile }]);
    expect(buildProposeRequest({ ...profiled, controlMode: "director" }).controllable_characters).toEqual([
      { name: "Elian" },
    ]);
  });

  it("asks for no quest once the switch is off", () => {
    const state = wizardReducer(filled, questsToggled(false));

    expect(buildProposeRequest(state).quests_enabled).toBe(false);
  });

  it("omits tone from the payload when it was never set", () => {
    const withoutTone: WizardState = { ...filled, tone: "" };

    const request = buildProposeRequest(withoutTone);

    expect(request.prompt_profile?.tone).toBeUndefined();
  });
});

describe("buildConfirmRequest", () => {
  it("throws without a proposal", () => {
    expect(() => buildConfirmRequest(initial)).toThrow();
  });

  it("builds decision arrays from the proposal state", () => {
    const state = wizardReducer(initial, proposalReceived(proposal));

    expect(buildConfirmRequest(state)).toEqual({
      proposal_id: proposal.proposal_id,
      run_name: "Die Schatten von Auenfall",
      character_decisions: [
        { entity_id: "char-1", role: "player", removed: false },
        { entity_id: "char-2", role: "npc", removed: false },
      ],
      item_decisions: [{ entity_id: "item-1", removed: false }],
    });
  });
});

describe("texts of a proposed character", () => {
  const world = {
    ...proposal.world,
    entities: proposal.world.entities.map((entity) =>
      entity.id === "char-2" ? { ...entity, profile: { ...EMPTY_PROFILE, age: "Mitte 30" } } : entity,
    ),
  };
  const received = wizardReducer(initial, proposalReceived({ ...proposal, world }));

  it("sends only what the user touched, starting from the proposed profile", () => {
    let state = wizardReducer(
      received,
      characterProfileEdited({ entityId: "char-2", field: "traits", value: "stur" }),
    );
    state = wizardReducer(state, characterDescriptionEdited({ entityId: "char-1", value: "Ein Kurier." }));

    expect(buildConfirmRequest(state).character_decisions).toEqual([
      { entity_id: "char-1", role: "player", removed: false, description: "Ein Kurier." },
      {
        entity_id: "char-2",
        role: "npc",
        removed: false,
        profile: { ...EMPTY_PROFILE, age: "Mitte 30", traits: "stur" },
      },
    ]);
  });

  it("forgets the edits when a new proposal arrives", () => {
    const edited = wizardReducer(
      received,
      characterDescriptionEdited({ entityId: "char-1", value: "Ein Kurier." }),
    );

    const state = wizardReducer(edited, proposalReceived(proposal));

    expect(state.characterDecisions["char-1"].description).toBeUndefined();
  });
});

describe("hasPlayableCharacter", () => {
  it("is false before a proposal exists", () => {
    expect(hasPlayableCharacter(initial)).toBe(false);
  });

  it("is true once a character is marked as player", () => {
    const state = wizardReducer(initial, proposalReceived(proposal));

    expect(hasPlayableCharacter(state)).toBe(true);
  });

  it("is false again once the sole player character is removed", () => {
    let state = wizardReducer(initial, proposalReceived(proposal));
    state = wizardReducer(state, characterRemovalToggled("char-1"));

    expect(hasPlayableCharacter(state)).toBe(false);
  });

  it("is false when every character is an NPC", () => {
    let state = wizardReducer(initial, proposalReceived(proposal));
    state = wizardReducer(state, characterRoleChanged({ entityId: "char-1", role: "npc" }));

    expect(hasPlayableCharacter(state)).toBe(false);
  });
});

describe("the proposed main quest", () => {
  const quest = {
    title: "Den Bruder finden",
    description: "Lio ist verschwunden.",
    stages: [{ text: "Den Bruder finden", target: 1 }],
  };
  const received = wizardReducer(initial, proposalReceived({ ...proposal, main_quest: quest }));
  const edited = (field: "title" | "description", value: string, state = received) =>
    wizardReducer(state, mainQuestEdited({ field, value }));

  it("is not sent while nothing was changed", () => {
    expect(buildConfirmRequest(received)).not.toHaveProperty("main_quest");
  });

  it("is sent with the changed texts only", () => {
    expect(buildConfirmRequest(edited("title", "Lio finden")).main_quest).toEqual({ title: "Lio finden" });
    expect(buildConfirmRequest(edited("description", "Er lebt.")).main_quest).toEqual({
      description: "Er lebt.",
    });
  });

  it("is not sent once a change is taken back", () => {
    const state = edited("title", quest.title, edited("title", "Lio finden"));

    expect(buildConfirmRequest(state)).not.toHaveProperty("main_quest");
  });

  it("forgets the changes when a new proposal arrives", () => {
    const state = wizardReducer(
      edited("title", "Lio finden"),
      proposalReceived({ ...proposal, main_quest: quest }),
    );

    expect(buildConfirmRequest(state)).not.toHaveProperty("main_quest");
  });

  it("is complete while both texts say something", () => {
    expect(hasCompleteMainQuest(received)).toBe(true);
    expect(hasCompleteMainQuest(edited("title", "  "))).toBe(false);
    expect(hasCompleteMainQuest(edited("description", ""))).toBe(false);
  });

  it("sends the complete list of stages once one changed", () => {
    const stages = [{ text: "Spuren finden", target: 3 }];
    const state = wizardReducer(received, mainQuestStagesEdited(stages));

    expect(buildConfirmRequest(state).main_quest).toEqual({ stages });
    expect(
      buildConfirmRequest(wizardReducer(state, mainQuestStagesEdited(quest.stages))),
    ).not.toHaveProperty("main_quest");
  });

  it("is incomplete while a stage has no text", () => {
    const state = wizardReducer(received, mainQuestStagesEdited([{ text: " ", target: 1 }]));

    expect(hasCompleteMainQuest(state)).toBe(false);
  });

  it("does not hold up a story without one", () => {
    expect(hasCompleteMainQuest(wizardReducer(initial, proposalReceived(proposal)))).toBe(true);
  });
});
