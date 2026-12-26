import { configureStore } from "@reduxjs/toolkit";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { ApiError } from "../../../../../src/api/client";
import type { ImageAccounts } from "../../../../../src/api/types";
import { ImageAccountSettings } from "../../../../../src/routes/Settings/ImageAccountSettings";

const UNCHANGED: ImageAccounts = {
  accounts: [
    { account_id: "standard", label: "Standard" },
    { account_id: "studio", label: "Studio" },
  ],
  active_account_id: "standard",
  updated_at: null,
  updated_by: null,
};
const STUDIO: ImageAccounts = {
  ...UNCHANGED,
  active_account_id: "studio",
  updated_at: "2026-12-26T12:00:00Z",
  updated_by: "testadmin",
};

function renderSettings() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <ImageAccountSettings />
    </Provider>,
  );
}

const choice = () => screen.findByRole("combobox", { name: "Konto für neue Bilder" });
const saveButton = () => screen.getByRole("button", { name: "Konto speichern" });

describe("ImageAccountSettings", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: true, turn_window: 3 });
    vi.spyOn(client, "fetchImageAccounts").mockResolvedValue(UNCHANGED);
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows the account in use and nothing to save until another one is chosen", async () => {
    renderSettings();

    expect(await choice()).toHaveValue("standard");
    expect(saveButton()).toBeDisabled();
  });

  it("saves the chosen account and shows who changed it", async () => {
    vi.mocked(client.fetchImageAccounts).mockResolvedValueOnce(UNCHANGED).mockResolvedValue(STUDIO);
    const save = vi.spyOn(client, "selectImageAccount").mockResolvedValue(STUDIO);
    renderSettings();

    await userEvent.selectOptions(await choice(), "Studio");
    await userEvent.click(saveButton());

    expect(save).toHaveBeenCalledWith("studio");
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
    expect(await choice()).toHaveValue("studio");
    expect(saveButton()).toBeDisabled();
  });

  it("shows the backend message when the account cannot be saved", async () => {
    vi.spyOn(client, "selectImageAccount").mockRejectedValue(
      new ApiError(422, { error: "image_account_unknown", detail: "Dieses Konto ist nicht eingerichtet." }),
    );
    renderSettings();

    await userEvent.selectOptions(await choice(), "Studio");
    await userEvent.click(saveButton());

    expect(await screen.findByText(/Dieses Konto ist nicht eingerichtet/)).toBeInTheDocument();
  });

  it("warns when the selected account is gone and lets another one be saved", async () => {
    vi.mocked(client.fetchImageAccounts).mockResolvedValue({ ...STUDIO, active_account_id: "alt" });
    const save = vi.spyOn(client, "selectImageAccount").mockResolvedValue(STUDIO);
    renderSettings();

    expect(await screen.findByText(/„alt“ ist auf dem Server nicht mehr eingerichtet/)).toBeInTheDocument();
    expect(saveButton()).toBeDisabled();
    await userEvent.selectOptions(await choice(), "Studio");
    await userEvent.click(saveButton());

    expect(save).toHaveBeenCalledWith("studio");
  });

  it("says so when no account is set up, without a choice", async () => {
    vi.mocked(client.fetchImageAccounts).mockResolvedValue({
      ...UNCHANGED,
      accounts: [],
      active_account_id: null,
    });
    renderSettings();

    expect(await screen.findByText(/noch kein Konto eingerichtet/)).toBeInTheDocument();
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
  });

  it("shows nothing and asks for no accounts while scene images are switched off", async () => {
    vi.mocked(client.fetchSceneImageCapabilities).mockResolvedValue({ enabled: false, turn_window: null });
    renderSettings();

    await waitFor(() => expect(client.fetchSceneImageCapabilities).toHaveBeenCalled());
    expect(screen.queryByText("Modal-Konto")).not.toBeInTheDocument();
    expect(client.fetchImageAccounts).not.toHaveBeenCalled();
  });
});
