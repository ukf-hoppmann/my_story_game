import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { GameSettings } from "../../../../../src/routes/Settings/GameSettings";

function renderGameSettings() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <GameSettings />
    </Provider>,
  );
}

describe("GameSettings", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchStorySummarySetting").mockResolvedValue({
      interval: 1,
      updated_at: null,
      updated_by: null,
    });
    vi.spyOn(client, "fetchTurnSchedule").mockResolvedValue({
      max_parallel_calls: 3,
      summary_alongside_extraction: true,
      updated_at: null,
      updated_by: null,
    });
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows the turn schedule below world tracking", async () => {
    vi.spyOn(client, "fetchWorldTracking").mockResolvedValue({
      enabled: true,
      updated_at: null,
      updated_by: null,
    });

    renderGameSettings();

    expect(await screen.findByRole("heading", { name: "Ablauf eines Zuges" })).toBeInTheDocument();
  });

  it("shows world tracking as switched on by default", async () => {
    vi.spyOn(client, "fetchWorldTracking").mockResolvedValue({
      enabled: true,
      updated_at: null,
      updated_by: null,
    });

    renderGameSettings();

    expect(await screen.findByRole("checkbox", { name: "Welt-Tracking" })).toBeChecked();
  });

  it("switches world tracking off and shows who changed it", async () => {
    vi.spyOn(client, "fetchWorldTracking")
      .mockResolvedValueOnce({ enabled: true, updated_at: null, updated_by: null })
      .mockResolvedValue({
        enabled: false,
        updated_at: "2026-10-11T12:00:00Z",
        updated_by: "testadmin",
      });
    const save = vi.spyOn(client, "saveWorldTracking").mockResolvedValue({
      enabled: false,
      updated_at: "2026-10-11T12:00:00Z",
      updated_by: "testadmin",
    });

    renderGameSettings();
    await userEvent.click(await screen.findByRole("checkbox", { name: "Welt-Tracking" }));

    expect(save).toHaveBeenCalledWith(false);
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "Welt-Tracking" })).not.toBeChecked();
  });
});
