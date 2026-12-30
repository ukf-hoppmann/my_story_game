import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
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

  it("says that the user is signed out and starts the login only on click", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ANONYMOUS);
    const login = vi.spyOn(auth, "login").mockImplementation(() => {});
    renderGate();

    expect(await screen.findByText("Du bist abgemeldet.")).toBeInTheDocument();
    expect(screen.queryByText("Geschützter Inhalt")).not.toBeInTheDocument();
    expect(login).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Anmelden" }));
    expect(login).toHaveBeenCalledOnce();
  });

  it("tells an unreachable server apart from being signed out, and can try again", async () => {
    vi.spyOn(client, "reportFrontendError").mockResolvedValue(undefined);
    const fetchSession = vi
      .spyOn(client, "fetchSession")
      .mockRejectedValueOnce(new Error("Failed to fetch"));
    renderGate();

    expect(await screen.findByText("Der Server ist nicht erreichbar.")).toBeInTheDocument();
    expect(screen.queryByText("Du bist abgemeldet.")).not.toBeInTheDocument();

    fetchSession.mockResolvedValue(SIGNED_IN);
    await userEvent.click(screen.getByRole("button", { name: "Erneut versuchen" }));
    expect(await screen.findByText("Geschützter Inhalt")).toBeInTheDocument();
  });

  it("notices a logout in another tab as soon as a request is refused", async () => {
    const fetchSession = vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    vi.spyOn(client, "listRuns").mockRejectedValue(
      new ApiError(401, { error: "unauthorized", detail: "Nicht angemeldet" }),
    );
    const store = renderGate();
    await screen.findByText("Geschützter Inhalt");

    fetchSession.mockResolvedValue(ANONYMOUS);
    await store.dispatch(apiSlice.endpoints.listRuns.initiate());

    expect(await screen.findByText("Du bist abgemeldet.")).toBeInTheDocument();
  });

  it("asks again when the window gets the focus", async () => {
    const fetchSession = vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    renderGate();
    await screen.findByText("Geschützter Inhalt");

    fetchSession.mockResolvedValue(ANONYMOUS);
    window.dispatchEvent(new Event("focus"));

    expect(await screen.findByText("Du bist abgemeldet.")).toBeInTheDocument();
  });
});
