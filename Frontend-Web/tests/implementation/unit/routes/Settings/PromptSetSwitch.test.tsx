import { configureStore } from "@reduxjs/toolkit";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { ApiError } from "../../../../../src/api/client";
import type { AdminPromptSetOverview } from "../../../../../src/api/types";
import { PromptSetSwitch } from "../../../../../src/routes/Settings/PromptSetSwitch";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

const overview: AdminPromptSetOverview = {
  active: "default",
  sets: [
    { label: "default", is_active: true },
    { label: "gemini", is_active: false },
    { label: "chatgpt", is_active: false },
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
      "chatgpt",
    ]);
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
      new ApiError(404, { error: "not_found", detail: "Der Prompt-Satz ist nicht vorhanden" }),
    );
    renderSwitch();

    await userEvent.selectOptions(
      await screen.findByRole("combobox", { name: "Aktiver Prompt-Satz" }),
      "gemini",
    );

    expect(await screen.findByText(/Der Prompt-Satz ist nicht vorhanden/)).toBeInTheDocument();
  });
});
