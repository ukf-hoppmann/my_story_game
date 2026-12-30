import { configureStore } from "@reduxjs/toolkit";
import type { GameConfiguration } from "../../../../src/api/types";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../src/api/apiSlice";
import * as auth from "../../../../src/api/auth";
import * as client from "../../../../src/api/client";
import { ApiError } from "../../../../src/api/client";
import appReducer from "../../../../src/app/appSlice";
import wizardReducer from "../../../../src/features/wizard/wizardSlice";
import { routes } from "../../../../src/routes/routes";
import { ADMIN, ANONYMOUS, SIGNED_IN } from "../../support/session";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer, wizard: wizardReducer, app: appReducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(
    <Provider store={buildStore()}>
      <RouterProvider router={router} />
    </Provider>,
  );
  return router;
}

describe("routes", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the Landing page at / without forcing a login", () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    const loginSpy = vi.spyOn(auth, "login").mockImplementation(() => {});
    renderAt("/");

    expect(
      screen.getByRole("heading", { name: "Geschichten, die deinen Entscheidungen folgen." }),
    ).toBeInTheDocument();
    expect(loginSpy).not.toHaveBeenCalled();
  });

  it("offers sign-in to anonymous visitors and starts the login on click", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    const loginSpy = vi.spyOn(auth, "login").mockImplementation(() => {});
    renderAt("/");

    await userEvent.click(await screen.findByRole("button", { name: "Anmelden" }));

    expect(loginSpy).toHaveBeenCalledOnce();
    expect(screen.queryByRole("button", { name: "Menü" })).not.toBeInTheDocument();
  });

  it("shows menu and sign-out instead of sign-in when a session exists", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    vi.spyOn(client, "endSession").mockResolvedValue({ logout_url: "http://provider.test/logout" });
    const leaveSpy = vi.spyOn(auth, "leaveAfterLogout").mockImplementation(() => {});
    renderAt("/");

    await userEvent.click(await screen.findByRole("button", { name: "Menü" }));

    expect(screen.queryByRole("button", { name: "Anmelden" })).not.toBeInTheDocument();
    expect(screen.getByText("TestPlayer")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Deine Geschichten" })).toHaveAttribute("href", "/library");
    expect(screen.getByRole("link", { name: "Neue Geschichte" })).toHaveAttribute("href", "/new");
    expect(screen.queryByRole("link", { name: "Einstellungen" })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Abmelden" }));
    await vi.waitFor(() => expect(leaveSpy).toHaveBeenCalledWith("http://provider.test/logout"));
  });

  it("stays on the page and says so when the logout fails", async () => {
    vi.spyOn(client, "endSession").mockRejectedValue(
      new ApiError(503, { error: "persistence_unavailable", detail: "Datenbank weg." }),
    );
    const leaveSpy = vi.spyOn(auth, "leaveAfterLogout").mockImplementation(() => {});
    renderAt("/");

    await userEvent.click(await screen.findByRole("button", { name: "Menü" }));
    await userEvent.click(screen.getByRole("button", { name: "Abmelden" }));

    expect(await screen.findByText("Fehler: Datenbank weg.")).toBeInTheDocument();
    expect(leaveSpy).not.toHaveBeenCalled();
  });

  it("does not start another login when the browser withholds the session", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    const loginSpy = vi.spyOn(auth, "login").mockImplementation(() => {});
    renderAt("/library?signed_in=1");

    expect(await screen.findByRole("alert")).toHaveTextContent("dein Browser schickt sie nicht mit");
    expect(
      screen.getByRole("heading", { name: "Geschichten, die deinen Entscheidungen folgen." }),
    ).toBeInTheDocument();
    expect(loginSpy).not.toHaveBeenCalled();
  });

  it("removes only the mark of the login from the address", async () => {
    vi.spyOn(client, "listRuns").mockResolvedValue({ runs: [] });
    const router = renderAt("/library?tab=2&signed_in=1");

    await vi.waitFor(() => expect(router.state.location.search).toBe("?tab=2"));
    expect(router.state.location.pathname).toBe("/library");
  });

  it("says when the login did not work", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    renderAt("/?login_error=1");

    expect(await screen.findByRole("alert")).toHaveTextContent("Die Anmeldung hat nicht geklappt.");
  });

  it("lists the settings in the menu for an admin and closes the menu on Escape", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ADMIN);
    renderAt("/");

    await userEvent.click(await screen.findByRole("button", { name: "Menü" }));
    expect(screen.getByRole("link", { name: "Einstellungen" })).toHaveAttribute("href", "/settings");

    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("link", { name: "Einstellungen" })).not.toBeInTheDocument();
  });

  it("does not call an unreachable server signed out", async () => {
    vi.spyOn(client, "reportFrontendError").mockResolvedValue(undefined);
    vi.spyOn(client, "fetchSession").mockRejectedValue(new Error("Failed to fetch"));
    renderAt("/");

    expect(
      await screen.findByRole("button", { name: "Server nicht erreichbar – erneut versuchen" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Anmelden" })).not.toBeInTheDocument();
  });

  it("renders the Bibliothek at /library once auth resolves", async () => {
    vi.spyOn(client, "listRuns").mockResolvedValue({ runs: [] });

    renderAt("/library");

    expect(await screen.findByRole("heading", { name: "Deine Geschichten" })).toBeInTheDocument();
  });

  it("renders the Wizard at /new once auth resolves", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue({
      package_id: "story.base",
      package_version: "1",
      categories: [],
    });

    renderAt("/new");

    expect(await screen.findByRole("heading", { name: "Welt" })).toBeInTheDocument();
  });

  it("renders the Play screen at /stories/:runId once auth resolves", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue({
      schema_version: 1,
      continuation_options: [],
      game_run: {
        id: "11111111-1111-1111-1111-111111111111",
        name: "Die Schatten von Auenfall",
        status: "active",
        current_revision: 1,
        members: [],
        created_at: "2026-09-10T00:00:00Z",
        updated_at: "2026-09-10T00:00:00Z",
      },
      game_state: {
        run_id: "11111111-1111-1111-1111-111111111111",
        revision: 1,
        configuration: {} as GameConfiguration,
        world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
        story: { turns: [], summaries: [], current_turn_sequence: 0, initialization: null },
      },
    });

    renderAt("/stories/11111111-1111-1111-1111-111111111111");

    expect(
      await screen.findByRole("heading", { name: "Die Schatten von Auenfall" }),
    ).toBeInTheDocument();
  });

  it("renders the settings at /settings for an admin", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ADMIN);
    vi.spyOn(client, "listAdminPrompts").mockResolvedValue({
      package_id: "story.base",
      package_version: "1",
      entries: [],
    });

    renderAt("/settings");

    expect(await screen.findByRole("heading", { name: "Einstellungen" })).toBeInTheDocument();
  });

  it("refuses /settings to a user without the admin role", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);

    renderAt("/settings");

    expect(await screen.findByText("Dafür fehlt dir die Berechtigung.")).toBeInTheDocument();
  });
});
