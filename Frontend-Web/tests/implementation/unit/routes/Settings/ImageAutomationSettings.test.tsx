import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import type { SceneImageAutomationSetting } from "../../../../../src/api/types";
import { ImageAutomationSettings } from "../../../../../src/routes/Settings/ImageAutomationSettings";

const OFF: SceneImageAutomationSetting = {
  enabled: false,
  every_turns: 5,
  updated_at: null,
  updated_by: null,
};
const SAVED: SceneImageAutomationSetting = {
  enabled: true,
  every_turns: 3,
  updated_at: "2026-12-25T12:00:00Z",
  updated_by: "testadmin",
};

function renderSettings() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <ImageAutomationSettings />
    </Provider>,
  );
}

const toggle = () => screen.findByRole("checkbox", { name: "Szenenbilder automatisch erzeugen" });
const turns = () => screen.getByRole("spinbutton", { name: "Abstand in Zügen" });
const saveButton = () => screen.getByRole("button", { name: "Automatik speichern" });

describe("ImageAutomationSettings", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: true, turn_window: 3 });
    vi.spyOn(client, "fetchSceneImageAutomationSetting").mockResolvedValue(OFF);
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows the automation as off with five turns until it is changed", async () => {
    renderSettings();

    expect(await toggle()).not.toBeChecked();
    expect(turns()).toHaveValue(5);
    expect(saveButton()).toBeDisabled();
  });

  it("saves the switch and the number of turns together and shows who changed it", async () => {
    vi.mocked(client.fetchSceneImageAutomationSetting).mockResolvedValueOnce(OFF).mockResolvedValue(SAVED);
    const save = vi.spyOn(client, "saveSceneImageAutomation").mockResolvedValue(SAVED);
    renderSettings();

    await userEvent.click(await toggle());
    await userEvent.clear(turns());
    await userEvent.type(turns(), "3");
    await userEvent.click(saveButton());

    expect(save).toHaveBeenCalledWith({ enabled: true, every_turns: 3 });
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
    expect(await toggle()).toBeChecked();
    expect(turns()).toHaveValue(3);
  });

  it.each(["", "0", "51", "2.5"])("does not save the turn count %j", async (value) => {
    renderSettings();
    await userEvent.click(await toggle());
    await userEvent.clear(turns());
    if (value !== "") {
      await userEvent.type(turns(), value);
    }

    expect(saveButton()).toBeDisabled();
  });

  it("says so when scene images are switched off in the server configuration", async () => {
    vi.mocked(client.fetchSceneImageCapabilities).mockResolvedValue({ enabled: false, turn_window: null });
    renderSettings();

    expect(await screen.findByText(/in der Server-Konfiguration ausgeschaltet/)).toBeInTheDocument();
  });
});
