import { configureStore } from "@reduxjs/toolkit";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../api/apiSlice";
import * as client from "../../api/client";
import { ApiError } from "../../api/client";
import type { AdminPromptSetOverview } from "../../api/types";
import { PromptSetSwitch } from "./PromptSetSwitch";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

const overview: AdminPromptSetOverview = {
  active: "default",
  sets: [
    { label: "default", is_active: true, missing_options: [] },
    { label: "gemini", is_active: false, missing_options: [] },
    { label: "kaputt", is_active: false, missing_options: ["tone/balanced"] },
  ],
};

function renderSwitch() {
  render(
    <Provider store={buildStore()}>
      <PromptSetSwitch />
    </Provider>,
  );
}

describe("PromptSetSwitch", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the sets with the active one selected", async () => {
    vi.spyOn(client, "listPromptSets").mockResolvedValue(overview);

    renderSwitch();

    const select = await screen.findByRole("combobox", { name: "Aktiver Prompt-Satz" });
    expect(select).toHaveValue("default");
    expect(screen.getAllByRole("option").map((option) => option.textContent)).toEqual([
      "default",
      "gemini",
      "kaputt (unvollständig)",
    ]);
  });

  it("does not offer a set that lacks options", async () => {
    vi.spyOn(client, "listPromptSets").mockResolvedValue(overview);

    renderSwitch();

    await screen.findByRole("combobox", { name: "Aktiver Prompt-Satz" });
    expect(screen.getByRole("option", { name: "kaputt (unvollständig)" })).toBeDisabled();
  });

  it("switches the set and shows the new one as active", async () => {
    const list = vi.spyOn(client, "listPromptSets").mockResolvedValue(overview);
    const select = vi.spyOn(client, "selectPromptSet").mockImplementation(async () => {
      list.mockResolvedValue({ ...overview, active: "gemini" });
      return { ...overview, active: "gemini" };
    });
    renderSwitch();

    await userEvent.selectOptions(
      await screen.findByRole("combobox", { name: "Aktiver Prompt-Satz" }),
      "gemini",
    );

    expect(select).toHaveBeenCalledWith("gemini");
    await waitFor(() =>
      expect(screen.getByRole("combobox", { name: "Aktiver Prompt-Satz" })).toHaveValue("gemini"),
    );
  });

  it("shows the backend's reason when the switch is refused", async () => {
    vi.spyOn(client, "listPromptSets").mockResolvedValue(overview);
    vi.spyOn(client, "selectPromptSet").mockRejectedValue(
      new ApiError(409, { error: "prompt_set_incompatible", detail: "Dem Satz fehlen Optionen" }),
    );
    renderSwitch();

    await userEvent.selectOptions(
      await screen.findByRole("combobox", { name: "Aktiver Prompt-Satz" }),
      "gemini",
    );

    expect(await screen.findByText(/Dem Satz fehlen Optionen/)).toBeInTheDocument();
  });
});
