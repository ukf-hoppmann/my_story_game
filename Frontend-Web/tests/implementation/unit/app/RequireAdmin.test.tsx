import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as client from "../../../../src/api/client";
import { RequireAdmin } from "../../../../src/app/RequireAdmin";
import { ADMIN, SIGNED_IN, renderGuarded } from "../../support/session";

describe("RequireAdmin", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the child route for an admin", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(ADMIN);
    renderGuarded(<RequireAdmin />, "Geheim");

    expect(await screen.findByText("Geheim")).toBeInTheDocument();
  });

  it("shows a no-access message to everyone else", async () => {
    vi.spyOn(client, "fetchSession").mockResolvedValue(SIGNED_IN);
    renderGuarded(<RequireAdmin />, "Geheim");

    expect(await screen.findByText("Dafür fehlt dir die Berechtigung.")).toBeInTheDocument();
    expect(screen.queryByText("Geheim")).not.toBeInTheDocument();
  });
});
