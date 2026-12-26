import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { APP_VERSION } from "../../../../../src/appVersion";
import { HeaderMenu } from "../../../../../src/components/AppHeader/HeaderMenu";

function renderMenu() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <MemoryRouter>
        <HeaderMenu username="player-one" admin={false} />
      </MemoryRouter>
    </Provider>,
  );
}

describe("HeaderMenu version line", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the frontend version baked in at build time and the backend's own", async () => {
    vi.spyOn(client, "fetchBackendVersion").mockResolvedValue("9.9.9");
    renderMenu();

    await userEvent.click(screen.getByRole("button", { name: "Menü" }));

    expect(await screen.findByText(`Frontend ${APP_VERSION} · Backend 9.9.9`)).toBeInTheDocument();
    expect(APP_VERSION).toMatch(/^\d+\.\d+\.\d+/);
  });

  it("shows a dash when the backend cannot be reached", async () => {
    vi.spyOn(client, "fetchBackendVersion").mockRejectedValue(new Error("down"));
    renderMenu();

    await userEvent.click(screen.getByRole("button", { name: "Menü" }));

    expect(await screen.findByText(`Frontend ${APP_VERSION} · Backend –`)).toBeInTheDocument();
  });
});
