import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from "vitest";
import * as auth from "../../../../src/api/auth";
import { apiSlice } from "../../../../src/api/apiSlice";
import * as client from "../../../../src/api/client";
import { ApiError } from "../../../../src/api/client";
import { RequireAuth } from "../../../../src/app/RequireAuth";
import { ANONYMOUS, SIGNED_IN, renderGuarded } from "../../support/session";

function renderGate() {
  return renderGuarded(<RequireAuth />, "Geschützter Inhalt");
}

describe("RequireAuth", () => {
  let login: MockInstance<typeof auth.login>;

  beforeEach(() => {
    login = vi.spyOn(auth, "login").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows a loading state until the backend answers", () => {
    vi.spyOn(client, "fetchSession").mockReturnValue(new Promise(() => {}));
    renderGate();

    expect(screen.getByText("Anmeldung wird geprüft …")).toBeInTheDocument();
  });

  it("renders the protected route for a signed-in user", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    renderGate();

    expect(await screen.findByText("Geschützter Inhalt")).toBeInTheDocument();
  });

  it("leads straight to the login when the page is opened signed out", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    renderGate();

    await vi.waitFor(() => expect(login).toHaveBeenCalledOnce());
    expect(screen.queryByText("Geschützter Inhalt")).not.toBeInTheDocument();
    expect(screen.queryByText("Startseite")).not.toBeInTheDocument();
  });

  it("tells an unreachable server apart from being signed out, and can try again", async () => {
    vi.spyOn(client, "reportFrontendError").mockResolvedValue(undefined);
    const fetchSession = vi
      .spyOn(client, "fetchSession")
      .mockRejectedValueOnce(new Error("Failed to fetch"));
    renderGate();

    expect(await screen.findByText("Der Server ist nicht erreichbar.")).toBeInTheDocument();
    expect(login).not.toHaveBeenCalled();

    fetchSession.mockResolvedValue(SIGNED_IN);
    await userEvent.click(screen.getByRole("button", { name: "Erneut versuchen" }));
    expect(await screen.findByText("Geschützter Inhalt")).toBeInTheDocument();
  });

  it("shows the start page after a logout in another tab, once a request is refused", async () => {
    const fetchSession = vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    vi.spyOn(client, "listRuns").mockRejectedValue(
      new ApiError(401, { error: "unauthorized", detail: "Nicht angemeldet" }),
    );
    const store = renderGate();
    await screen.findByText("Geschützter Inhalt");

    fetchSession.mockResolvedValue(ANONYMOUS);
    await store.dispatch(apiSlice.endpoints.listRuns.initiate());

    expect(await screen.findByText("Startseite")).toBeInTheDocument();
    expect(login).not.toHaveBeenCalled();
  });

  it("shows the start page after a logout in another tab, once the window gets the focus", async () => {
    const fetchSession = vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    renderGate();
    await screen.findByText("Geschützter Inhalt");

    fetchSession.mockResolvedValue(ANONYMOUS);
    window.dispatchEvent(new Event("focus"));

    expect(await screen.findByText("Startseite")).toBeInTheDocument();
    expect(login).not.toHaveBeenCalled();
  });
});
