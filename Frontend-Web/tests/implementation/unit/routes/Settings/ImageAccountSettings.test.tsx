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
    { account_id: "standard", label: "Standard", editable: false, readable: true },
    { account_id: "studio", label: "Studio", editable: true, readable: true },
  ],
  active_account_id: "standard",
  updated_at: null,
  updated_by: null,
  can_edit: true,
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

  it("enters a new account and says whether its token was accepted", async () => {
    const save = vi.spyOn(client, "saveImageAccount").mockResolvedValue({
      account_id: "ui-1",
      accounts: UNCHANGED,
      check: "rejected",
    });
    renderSettings();

    await userEvent.click(await screen.findByRole("button", { name: "Neues Konto" }));
    const submit = screen.getByRole("button", { name: "Speichern und prüfen" });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Name"), "Neu");
    await userEvent.type(screen.getByLabelText("Adresse des Bilddienstes"), "https://neu.modal.run");
    await userEvent.type(screen.getByLabelText("Key (wk-…)"), "wk-neu");
    await userEvent.type(screen.getByLabelText("Secret (ws-…)"), "ws-neu");
    await userEvent.click(submit);

    expect(save).toHaveBeenCalledWith(null, {
      label: "Neu",
      url: "https://neu.modal.run",
      key: "wk-neu",
      secret: "ws-neu",
    });
    expect(await screen.findByText(/„Neu“: Token abgelehnt/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Secret (ws-…)")).not.toBeInTheDocument();
  });

  it("changes an entered account without asking for its token again", async () => {
    const save = vi.spyOn(client, "saveImageAccount").mockResolvedValue({
      account_id: "studio",
      accounts: UNCHANGED,
      check: "valid",
    });
    renderSettings();

    expect(await screen.findByRole("button", { name: "Studio prüfen" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Standard ändern" })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Studio ändern" }));
    await userEvent.type(screen.getByLabelText("Name"), " 2");
    await userEvent.click(screen.getByRole("button", { name: "Speichern und prüfen" }));

    expect(save).toHaveBeenCalledWith("studio", { label: "Studio 2", url: "", key: "", secret: "" });
  });

  it("checks an account on request", async () => {
    const check = vi.spyOn(client, "checkImageAccount").mockResolvedValue({ status: "valid" });
    renderSettings();

    await userEvent.click(await screen.findByRole("button", { name: "Standard prüfen" }));

    expect(check).toHaveBeenCalledWith("standard");
    expect(await screen.findByText(/„Standard“: Token angenommen/)).toBeInTheDocument();
  });

  it("offers no entry while the server has no key for it", async () => {
    vi.mocked(client.fetchImageAccounts).mockResolvedValue({ ...UNCHANGED, can_edit: false });
    renderSettings();

    expect(await screen.findByText(/STORY_GAME_SECRET_KEY/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Neues Konto" })).not.toBeInTheDocument();
  });
});
