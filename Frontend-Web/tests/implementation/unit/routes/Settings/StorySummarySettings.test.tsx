import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { StorySummarySettings } from "../../../../../src/routes/Settings/StorySummarySettings";

const FIELD = "Zusammenfassung alle … Züge";

function renderSettings() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <StorySummarySettings />
    </Provider>,
  );
}

function stored(interval: number, by: string | null = null) {
  return { interval, updated_at: by ? "2026-12-26T12:00:00Z" : null, updated_by: by };
}

describe("StorySummarySettings", () => {
  afterEach(() => vi.restoreAllMocks());

  it("shows the interval in force and nothing to save", async () => {
    vi.spyOn(client, "fetchStorySummarySetting").mockResolvedValue(stored(3));

    renderSettings();

    expect(await screen.findByLabelText(FIELD)).toHaveValue(3);
    expect(screen.getByRole("button", { name: "Speichern" })).toBeDisabled();
    expect(screen.queryByText(/Zuletzt geändert/)).not.toBeInTheDocument();
  });

  it("saves a new interval and shows who changed it", async () => {
    vi.spyOn(client, "fetchStorySummarySetting")
      .mockResolvedValueOnce(stored(1))
      .mockResolvedValue(stored(5, "testadmin"));
    const save = vi
      .spyOn(client, "saveStorySummarySetting")
      .mockResolvedValue(stored(5, "testadmin"));

    renderSettings();
    const field = await screen.findByLabelText(FIELD);
    await userEvent.clear(field);
    await userEvent.type(field, "5");
    await userEvent.click(screen.getByRole("button", { name: "Speichern" }));

    expect(save).toHaveBeenCalledWith(5);
    expect(await screen.findByText(/testadmin/)).toBeInTheDocument();
  });

  it.each(["0", "21", "2.5", ""])("does not save the value %j", async (value) => {
    vi.spyOn(client, "fetchStorySummarySetting").mockResolvedValue(stored(3));

    renderSettings();
    const field = await screen.findByLabelText(FIELD);
    await userEvent.clear(field);
    if (value) await userEvent.type(field, value);

    expect(screen.getByRole("button", { name: "Speichern" })).toBeDisabled();
    expect(screen.getByRole("alert")).toHaveTextContent("Bitte eine ganze Zahl von 1 bis 20");
  });
});
