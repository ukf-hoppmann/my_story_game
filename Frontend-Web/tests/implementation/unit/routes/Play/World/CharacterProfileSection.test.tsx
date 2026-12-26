import { configureStore } from "@reduxjs/toolkit";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../../src/api/apiSlice";
import * as client from "../../../../../../src/api/client";
import { ApiError } from "../../../../../../src/api/client";
import type { GameState, WorldEntity } from "../../../../../../src/api/types";
import { EMPTY_PROFILE } from "../../../../../../src/components/CharacterProfile/characterProfile";
import { CharacterProfileSection, type CharacterEditing } from "../../../../../../src/routes/Play/World/CharacterProfileSection";

const BRINA: WorldEntity = {
  id: "brina",
  kind: "character",
  label: "Brina",
  description: "Führt die Bibliothek.",
  actor: { role: "npc" },
  conditions: [],
  aliases: [],
  profile: { ...EMPTY_PROFILE, age: "Mitte 30", edited_by_user: false },
};

function section(entity: WorldEntity, editing?: Partial<CharacterEditing>) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  const full = editing && { runId: "run", revision: 4, turnRunning: false, onConflict: vi.fn(), ...editing };
  return (
    <Provider store={store}>
      <CharacterProfileSection entity={entity} editing={full} />
    </Provider>
  );
}

const button = (name: string) => screen.getByRole("button", { name });

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Profile of a character", () => {
  it("shows only filled fields and is read-only without editing", () => {
    render(section(BRINA));

    expect(screen.getByText("Mitte 30")).toBeInTheDocument();
    expect(screen.getByText("Alter")).toBeInTheDocument();
    expect(screen.queryByText("Geschlecht")).not.toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("names the gender in words", () => {
    render(section({ ...BRINA, profile: { ...EMPTY_PROFILE, gender: "diverse" } }));

    expect(screen.getByText("Geschlecht")).toBeInTheDocument();
    expect(screen.getByText("divers")).toBeInTheDocument();
  });

  it("offers the gender as a choice that can be taken back", async () => {
    const edit = vi.spyOn(client, "editCharacter").mockResolvedValue({} as GameState);
    render(section({ ...BRINA, profile: { ...EMPTY_PROFILE, gender: "male" } }, {}));

    await userEvent.click(button("Figur bearbeiten"));
    const gender = screen.getByRole("combobox", { name: "Geschlecht" });
    expect(within(gender).getAllByRole("option").map((option) => option.textContent)).toEqual([
      "nicht festgelegt",
      "männlich",
      "weiblich",
      "divers",
    ]);
    expect(gender).toHaveValue("male");
    await userEvent.selectOptions(gender, "nicht festgelegt");
    await userEvent.click(button("Speichern"));

    expect(edit.mock.calls[0][2].profile).toEqual(EMPTY_PROFILE);
  });

  it("says when nothing is known yet", () => {
    render(section({ ...BRINA, profile: null }, {}));

    expect(screen.getByText("Noch nichts festgelegt.")).toBeInTheDocument();
    expect(button("Figur bearbeiten")).toBeInTheDocument();
  });

  it("saves description and all six fields against the current revision", async () => {
    const edit = vi.spyOn(client, "editCharacter").mockResolvedValue({} as GameState);
    render(section(BRINA, {}));

    await userEvent.click(button("Figur bearbeiten"));
    expect(button("Speichern")).toBeDisabled();
    await userEvent.clear(screen.getByLabelText("Alter"));
    await userEvent.type(screen.getByLabelText("Fähigkeiten"), "liest Karten");
    await userEvent.click(button("Speichern"));

    expect(edit).toHaveBeenCalledWith("run", "brina", {
      base_revision: 4,
      description: "Führt die Bibliothek.",
      profile: { ...EMPTY_PROFILE, abilities: "liest Karten" },
    });
    await waitFor(() => expect(button("Figur bearbeiten")).toBeInTheDocument());
  });

  it("keeps a field a turn filled while the user was typing in another", async () => {
    const edit = vi.spyOn(client, "editCharacter").mockResolvedValue({} as GameState);
    const { rerender } = render(section(BRINA, {}));
    await userEvent.click(button("Figur bearbeiten"));
    await userEvent.type(screen.getByLabelText("Charakterzüge"), "still");

    rerender(section({ ...BRINA, profile: { ...EMPTY_PROFILE, age: "Mitte 30", gender: "female" } }, { revision: 5 }));
    await userEvent.click(button("Speichern"));

    expect(edit).toHaveBeenCalledWith("run", "brina", {
      base_revision: 5,
      description: "Führt die Bibliothek.",
      profile: { ...EMPTY_PROFILE, age: "Mitte 30", gender: "female", traits: "still" },
    });
  });

  describe("name and further names", () => {
    const STRANGER: WorldEntity = { ...BRINA, label: "hagere Frau", aliases: ["Botin"] };
    const NAME = "Name";
    const ALIASES = "Weitere Namen (einer je Zeile)";

    async function save(entity: WorldEntity, act: () => Promise<void>) {
      const edit = vi.spyOn(client, "editCharacter").mockResolvedValue({} as GameState);
      render(section(entity, {}));
      await userEvent.click(button("Figur bearbeiten"));
      await act();
      await userEvent.click(button("Speichern"));
      return edit.mock.calls[0][2];
    }

    it("keeps the former name as a further name when the user renames a character", async () => {
      const sent = await save(STRANGER, async () => {
        expect(screen.getByLabelText(NAME)).toHaveValue("hagere Frau");
        expect(screen.getByLabelText(ALIASES)).toHaveValue("Botin");
        await userEvent.clear(screen.getByLabelText(NAME));
        await userEvent.type(screen.getByLabelText(NAME), "Marte");
        expect(screen.getByLabelText(ALIASES)).toHaveValue("hagere Frau\nBotin");
      });

      expect(sent).toMatchObject({ name: "Marte", aliases: ["hagere Frau", "Botin"] });
    });

    it("lets the user take the former name out again", async () => {
      const sent = await save(STRANGER, async () => {
        await userEvent.type(screen.getByLabelText(NAME), " Vell");
        await userEvent.clear(screen.getByLabelText(ALIASES));
      });

      expect(sent).toMatchObject({ name: "hagere Frau Vell", aliases: [] });
    });

    it("suggests the former name also after the further names were changed", async () => {
      const sent = await save(STRANGER, async () => {
        await userEvent.type(screen.getByLabelText(ALIASES), "{enter} Läuferin {enter}");
        await userEvent.type(screen.getByLabelText(NAME), "!");
      });

      expect(sent.aliases).toEqual(["hagere Frau", "Botin", "Läuferin"]);
    });

    it("sends neither when the user changed only the profile", async () => {
      const sent = await save(STRANGER, () => userEvent.type(screen.getByLabelText("Fähigkeiten"), "reitet"));

      expect(sent).not.toHaveProperty("name");
      expect(sent).not.toHaveProperty("aliases");
    });

    it("cannot save without a name", async () => {
      render(section(STRANGER, {}));
      await userEvent.click(button("Figur bearbeiten"));
      await userEvent.clear(screen.getByLabelText(NAME));

      expect(button("Speichern")).toBeDisabled();
    });
  });

  it("cannot save while a turn is being narrated", async () => {
    render(section(BRINA, { turnRunning: true }));

    await userEvent.click(button("Figur bearbeiten"));
    await userEvent.selectOptions(screen.getByLabelText("Geschlecht"), "weiblich");

    expect(button("Speichern")).toBeDisabled();
    expect(screen.getByRole("status")).toHaveTextContent("Während erzählt wird");
  });

  it("keeps the input and reloads when saving is refused", async () => {
    const onConflict = vi.fn();
    vi.spyOn(client, "editCharacter").mockRejectedValue(new ApiError(409, { error: "revision_conflict", detail: "alt" }));
    render(section(BRINA, { onConflict }));

    await userEvent.click(button("Figur bearbeiten"));
    await userEvent.selectOptions(screen.getByLabelText("Geschlecht"), "weiblich");
    await userEvent.click(button("Speichern"));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(/inzwischen geändert/));
    expect(screen.getByLabelText("Geschlecht")).toHaveValue("female");
    expect(onConflict).toHaveBeenCalled();
  });
});
