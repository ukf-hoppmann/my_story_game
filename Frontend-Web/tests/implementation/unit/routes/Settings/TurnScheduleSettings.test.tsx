import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import type { TurnScheduleSetting } from "../../../../../src/api/types";
import { TurnScheduleSettings } from "../../../../../src/routes/Settings/TurnScheduleSettings";

const DEFAULT: TurnScheduleSetting = {
  max_parallel_calls: 3,
  summary_alongside_extraction: true,
  updated_at: null,
  updated_by: null,
};
const CHANGED = { updated_at: "2026-12-26T12:00:00Z", updated_by: "testadmin" };

function renderSettings() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <TurnScheduleSettings />
    </Provider>,
  );
}

const calls = () => screen.findByRole("combobox", { name: "Gleichzeitige Modellaufrufe" });
const alongside = () =>
  screen.findByRole("checkbox", { name: "Zusammenfassung parallel zur Welt-Erfassung" });

describe("TurnScheduleSettings", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchTurnSchedule").mockResolvedValue(DEFAULT);
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows three calls with the summary alongside until it is changed", async () => {
    renderSettings();

    expect(await calls()).toHaveValue("3");
    expect(await alongside()).toBeChecked();
  });

  it("names up to five model calls, one of them for the main quest", async () => {
    renderSettings();

    const hint = await screen.findByText(/bis zu fünf Modellaufrufe/);
    expect(hint).toHaveTextContent("drei für die Welt");
    expect(hint).toHaveTextContent("einen für die Hauptquest");
    expect(hint).toHaveTextContent("noch einer für die nächste");
    expect(hint).toHaveTextContent("LM Studio");
  });

  it("saves a new number of calls and shows who changed it", async () => {
    const saved = { ...DEFAULT, ...CHANGED, max_parallel_calls: 2 };
    vi.mocked(client.fetchTurnSchedule).mockResolvedValueOnce(DEFAULT).mockResolvedValue(saved);
    const save = vi.spyOn(client, "saveTurnSchedule").mockResolvedValue(saved);
    renderSettings();

    await userEvent.selectOptions(await calls(), "2");

    expect(save).toHaveBeenCalledWith({ max_parallel_calls: 2, summary_alongside_extraction: true });
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
    expect(await calls()).toHaveValue("2");
  });

  it("lets the summary wait for the extraction", async () => {
    const saved = { ...DEFAULT, ...CHANGED, summary_alongside_extraction: false };
    vi.mocked(client.fetchTurnSchedule).mockResolvedValueOnce(DEFAULT).mockResolvedValue(saved);
    const save = vi.spyOn(client, "saveTurnSchedule").mockResolvedValue(saved);
    renderSettings();

    await userEvent.click(await alongside());

    expect(save).toHaveBeenCalledWith({ max_parallel_calls: 3, summary_alongside_extraction: false });
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
    expect(await alongside()).not.toBeChecked();
  });

  it("switches the summary choice off when everything runs one after the other", async () => {
    vi.mocked(client.fetchTurnSchedule).mockResolvedValue({ ...DEFAULT, max_parallel_calls: 1 });
    renderSettings();

    expect(await alongside()).toBeDisabled();
    expect(await alongside()).not.toBeChecked();
  });
});
