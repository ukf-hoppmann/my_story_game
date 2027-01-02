// The library and a game: pages, the back button, unsent texts and asking
// again, with test doubles for the plugins and the backend.
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { apiSlice } from "@web/api/apiSlice";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { LOCK_AFTER_MS } from "../src/app/sessionController";
import { readDraft } from "../src/ui/drafts";
import { createDoubles } from "./doubles";

const turn = (sequence: number, input: string | null, narration: string) => ({
  id: `t${sequence}`,
  input_id: `i${sequence}`,
  sequence,
  player_input: input,
  narration,
  based_on_revision: sequence,
  resulting_revision: sequence + 1,
  completed_at: "2027-01-01T10:00:00Z",
});

const document_ = (status: "active" | "draft" = "active", quests = true) => ({
  schema_version: 1,
  game_run: {
    id: "r1",
    name: "Sektor Vier G",
    status,
    current_revision: 3,
    members: [{ issuer: "i", subject: "s", game_role: "owner", controlled_entity_ids: [] }],
    created_at: "2027-01-01T10:00:00Z",
    updated_at: "2027-01-01T10:00:00Z",
  },
  game_state: {
    revision: 3,
    configuration: { quests_enabled: quests },
    world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
    story: {
      initialization: { prompt: "p", narration: "Das Schiff trieb.", completed_at: "2027-01-01T10:00:00Z" },
      turns: [turn(1, "Ich sehe nach.", "Panjo nickte."), turn(2, null, "Er schwieg.")],
      summaries: [],
      current_turn_sequence: 2,
    },
  },
  continuation_options: ["Ich rufe.", "Ich warte."],
});

let game: ReturnType<typeof document_>;
let requests: { method: string; path: string; body: unknown }[];
let down: boolean;
/** While set, a request for the game stays open until it resolves, and then fails. */
let held: Promise<void> | null;

beforeEach(() => {
  localStorage.clear();
  game = document_();
  requests = [];
  down = false;
  held = null;
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = new URL(url).pathname.replace("/api/v1", "");
    requests.push({ method: init.method ?? "GET", path, body: init.body && JSON.parse(init.body as string) });
    if (down) throw new TypeError("Failed to fetch");
    if (held && path === "/runs/r1") {
      await held;
      throw new TypeError("Failed to fetch");
    }
    const body: Record<string, unknown> = {
      "/session": { authenticated: true, username: "Alex", is_admin: false },
      "/runs": {
        runs: [
          { id: "r1", name: "Sektor Vier G", status: game.game_run.status, current_revision: 3, game_role: "owner", updated_at: "2027-01-01T10:00:00Z" },
        ],
      },
      "/runs/r1": game,
      "/auth/logout": { logout_url: "https://provider.example.com" },
      "/runs/r1/turns": { input_id: "i3", status: "pending" },
      "/runs/r1/inputs/i3": { input_id: "i3", text: "Ich gehe.", status: "pending", error: null, result: null },
    };
    return path in body
      ? new Response(JSON.stringify(body[path]), { status: 200 })
      : new Response(JSON.stringify({ error: "not_found", detail: "nein" }), { status: 404 });
  });
});

afterEach(() => vi.unstubAllGlobals());

async function openApp(protect = false) {
  const doubles = createDoubles({ stored: "token-1", protect });
  const app = createApp(doubles.dependencies);
  const view = render(<App {...app} />);
  await act(() => app.controller.start());
  await screen.findByRole("button", { name: /Sektor Vier G/ });
  return { ...doubles, ...app, ...view };
}

async function openGame(protect = false) {
  const opened = await openApp(protect);
  await userEvent.click(screen.getByRole("button", { name: /Sektor Vier G/ }));
  await screen.findByRole("heading", { name: "Sektor Vier G" });
  return opened;
}

const field = () => screen.getByRole("textbox", { name: "Deine Handlung" });
const tab = (name: string) => within(screen.getByRole("navigation", { name: "Spiel" })).getByRole("button", { name });
const asked = (path: string) => requests.filter((request) => request.path === path).length;

test("the story shows as bubbles with the turn, a continuation inside its box", async () => {
  await openGame();

  expect(screen.getByText("Eröffnung")).toBeInTheDocument();
  expect(screen.getByText("Ich sehe nach.")).toBeInTheDocument();
  expect(screen.getByText("Panjo nickte.").closest(".bubble")).toBe(screen.getByText("Er schwieg.").closest(".bubble"));
});

test("changing the page keeps the typed text", async () => {
  await openGame();
  await userEvent.type(field(), "Ich gehe.");

  await userEvent.click(tab("Welt"));
  expect(screen.getByRole("button", { name: "Figuren" })).toBeInTheDocument();
  expect(tab("Welt")).toHaveAttribute("aria-current", "page");
  await userEvent.click(tab("Geschichte"));

  expect(field()).toHaveValue("Ich gehe.");
});

test("without quests there is no page Ziele, a draft has no Stil", async () => {
  game = document_("draft", false);
  await openGame();

  expect(screen.getByRole("button", { name: "Spiel starten" })).toBeInTheDocument();
  expect(within(screen.getByRole("navigation")).queryByRole("button", { name: "Ziele" })).not.toBeInTheDocument();
  expect(within(screen.getByRole("navigation")).queryByRole("button", { name: "Stil" })).not.toBeInTheDocument();
});

test("the back button closes what is open, then goes back, then leaves", async () => {
  const { pressBack, dependencies } = await openGame();
  await userEvent.click(tab("Chronik"));
  await userEvent.click(screen.getByRole("button", { name: "Menü" }));

  act(pressBack);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(tab("Chronik")).toBeInTheDocument();

  act(pressBack);
  expect(screen.getByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
  expect(dependencies.backButton.leave).not.toHaveBeenCalled();

  act(pressBack);
  expect(dependencies.backButton.leave).toHaveBeenCalledTimes(1);
});

test("behind the lock the back button changes nothing", async () => {
  const { pressBack, away, dependencies } = await openGame(true);
  dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
  await act(async () => away(LOCK_AFTER_MS + 1));

  act(pressBack);

  expect(dependencies.backButton.leave).toHaveBeenCalledTimes(1);
  expect(screen.getByText("Sektor Vier G")).toBeInTheDocument();
});

test("a suggestion goes into the field and an unsent text is stored", async () => {
  await openGame();

  await userEvent.click(screen.getByRole("button", { name: "2 Vorschläge" }));
  await userEvent.click(screen.getByRole("button", { name: "Ich warte." }));

  expect(field()).toHaveValue("Ich warte.");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(readDraft("r1")).toBe("Ich warte.");
});

test("an unsent text is there again after the app was ended", async () => {
  const first = await openGame();
  await userEvent.type(field(), "Später.");
  first.unmount();

  await openGame();

  expect(field()).toHaveValue("Später.");
});

test("signing out forgets the unsent texts", async () => {
  await openGame();
  await userEvent.type(field(), "Geheim.");

  await userEvent.click(screen.getByRole("button", { name: "Menü" }));
  await userEvent.click(screen.getByRole("button", { name: "Abmelden" }));

  await screen.findByRole("button", { name: "Anmelden" });
  expect(readDraft("r1")).toBe("");
});

test("sending shows the action at once and that it is being told", async () => {
  await openGame();
  await userEvent.type(field(), "Ich gehe.");

  await userEvent.click(screen.getByRole("button", { name: "Handlung ausführen" }));

  expect(await screen.findByText("wird erzählt…")).toBeInTheDocument();
  expect(screen.getByText("Ich gehe.", { selector: "p" })).toBeInTheDocument();
  expect(requests.find((request) => request.path === "/runs/r1/turns")?.body).toEqual({ player_input: "Ich gehe." });
});

test("coming back to the front asks the backend again", async () => {
  const { away } = await openGame();
  const before = asked("/runs/r1");

  await act(async () => away(1_000));

  await waitFor(() => expect(asked("/runs/r1")).toBeGreaterThan(before));
});

test("what failed behind the lock is asked again after unlocking", async () => {
  const { away, dependencies, store } = await openApp(true);
  down = true;
  await userEvent.click(screen.getByRole("button", { name: /Sektor Vier G/ }));
  // Loading and failed look alike here: wait for the failure itself.
  await waitFor(() => expect(apiSlice.endpoints.loadRun.select("r1")(store.getState()).isError).toBe(true));
  dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
  await act(async () => away(LOCK_AFTER_MS + 1));
  down = false;
  dependencies.vault.load.mockResolvedValue({ status: "ready", token: "token-1" });

  await userEvent.click(screen.getByRole("button", { name: "Mit Fingerabdruck entsperren" }));

  expect(await screen.findByText("Das Schiff trieb.")).toBeInTheDocument();
});

test("a request still open at unlocking is asked again once it fails", async () => {
  const { away, dependencies } = await openApp(true);
  let fail = () => {};
  held = new Promise((resolve) => (fail = resolve));
  await userEvent.click(screen.getByRole("button", { name: /Sektor Vier G/ }));
  await waitFor(() => expect(asked("/runs/r1")).toBe(1));
  dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
  await act(async () => away(LOCK_AFTER_MS + 1));
  dependencies.vault.load.mockResolvedValue({ status: "ready", token: "token-1" });
  await userEvent.click(screen.getByRole("button", { name: "Mit Fingerabdruck entsperren" }));

  // Only now does the old request fail; the backend answers the next one.
  held = null;
  await act(async () => fail());

  expect(await screen.findByText("Das Schiff trieb.")).toBeInTheDocument();
  expect(asked("/runs/r1")).toBe(2);
});
