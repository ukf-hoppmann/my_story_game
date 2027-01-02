// The app on wide windows: the bar at the left, story and page side by side, and
// nothing typed or opened is lost when the width changes.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { createDoubles } from "./doubles";

const game = () => ({
  schema_version: 1,
  game_run: {
    id: "r1", name: "Sektor Vier G", status: "active", current_revision: 3,
    members: [{ issuer: "i", subject: "s", game_role: "owner", controlled_entity_ids: [] }],
    created_at: "2027-01-01T10:00:00Z", updated_at: "2027-01-01T10:00:00Z",
  },
  game_state: {
    revision: 3,
    configuration: { quests_enabled: true },
    world: {
      entities: [
        {
          id: "panjo", kind: "character", label: "Panjo", description: "Offizier", actor: { role: "npc" },
          conditions: [], aliases: [],
        },
      ],
      links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [],
    },
    story: {
      initialization: { prompt: "p", narration: "Das Schiff trieb.", completed_at: "2027-01-01T10:00:00Z" },
      turns: [], summaries: [], current_turn_sequence: 2,
    },
  },
  continuation_options: ["Ich rufe die Kommandantin."],
});

/** Makes the window that large, as turning the device does. */
function resize(width: number, height: number) {
  act(() => {
    Object.assign(window, { innerWidth: width, innerHeight: height });
    window.dispatchEvent(new Event("resize"));
  });
}

beforeEach(() => {
  localStorage.clear();
  vi.stubGlobal("fetch", async (url: string) => {
    const path = new URL(url).pathname.replace("/api/v1", "");
    const body: Record<string, unknown> = {
      "/session": { authenticated: true, username: "Alex", is_admin: false },
      "/runs": { runs: [{ id: "r1", name: "Sektor Vier G", status: "active", current_revision: 3, game_role: "owner", updated_at: "2027-01-01T10:00:00Z" }] },
      "/runs/r1": game(),
      "/settings/world-tracking": { enabled: true },
    };
    return path in body
      ? new Response(JSON.stringify(body[path]), { status: 200 })
      : new Response(JSON.stringify({ error: "not_found", detail: "nein" }), { status: 404 });
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  resize(390, 844);
});

async function openGame(width: number, height: number) {
  resize(width, height);
  const doubles = createDoubles({ stored: "token-1" });
  const app = createApp(doubles.dependencies);
  render(<App {...app} />);
  await act(() => app.controller.start());
  await userEvent.click(await screen.findByRole("button", { name: /Sektor Vier G/ }));
  await screen.findByRole("textbox", { name: "Deine Handlung" });
  return doubles;
}

const press = (name: RegExp | string) => userEvent.click(screen.getByRole("button", { name }));
const composer = () => screen.getByRole("textbox", { name: "Deine Handlung" });
const bar = () => screen.getByRole("navigation", { name: "Spiel" });

test("on a wide window the story stays beside the chosen page", async () => {
  await openGame(1280, 800);
  expect(screen.queryByRole("heading", { level: 2, name: "Welt" })).not.toBeInTheDocument();
  await press("Welt");

  expect(composer()).toBeInTheDocument();
  expect(screen.getByRole("heading", { level: 2, name: "Welt" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Panjo/ })).toBeInTheDocument();

  await press("Geschichte");
  expect(screen.queryByRole("button", { name: /Panjo/ })).not.toBeInTheDocument();
  expect(composer()).toBeInTheDocument();
});

test("the bar holds the way back on a wide window, and only there", async () => {
  await openGame(1280, 800);
  expect(within(bar()).getByRole("button", { name: "Zurück" })).toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: "Zurück" })).toHaveLength(1);

  resize(390, 844);
  expect(within(bar()).queryByRole("button", { name: "Zurück" })).not.toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: "Zurück" })).toHaveLength(1);
});

test("changing the width keeps unsent text and an open list", async () => {
  await openGame(390, 844);
  await userEvent.type(composer(), "Ich warte.");
  await press(/Vorschl/);
  const field = composer();

  for (const [width, height] of [[600, 960], [1280, 800], [390, 844]]) {
    resize(width, height);
    expect(composer()).toBe(field);
    expect(field).toHaveValue("Ich warte.");
    expect(screen.getByRole("dialog")).toHaveTextContent("Kommandantin");
  }
});

test("narrowing keeps the story, its field and list, while another page is chosen", async () => {
  await openGame(1280, 800);
  await press("Welt");
  await userEvent.type(composer(), "Halt.");
  await press(/Vorschl/);
  const field = composer();

  resize(800, 1280);
  expect(screen.getByRole("dialog")).toHaveTextContent("Kommandantin");
  expect(screen.getByDisplayValue("Halt.")).toBe(field);
});

test("changing the width keeps the page and an unsaved character", async () => {
  await openGame(390, 844);
  await press("Welt");
  await press(/Panjo/);
  await press("Figur bearbeiten");
  const name = screen.getByRole("textbox", { name: "Name" });
  await userEvent.type(name, " II");

  for (const [width, height] of [[1280, 800], [600, 960], [390, 844]]) {
    resize(width, height);
    expect(screen.getByRole("textbox", { name: "Name" })).toBe(name);
    expect(name).toHaveValue("Panjo II");
  }
});

test("the bar asks before it drops an unsaved character", async () => {
  await openGame(1280, 800);
  await press("Welt");
  await press(/Panjo/);
  await press("Figur bearbeiten");
  await userEvent.type(screen.getByRole("textbox", { name: "Name" }), " II");

  await press("Ziele");
  expect(screen.getByRole("dialog", { name: /verwerfen/i })).toBeInTheDocument();
  await userEvent.click(within(screen.getByRole("dialog", { name: /verwerfen/i })).getByRole("button", { name: "Weiter bearbeiten" }));
  expect(screen.getByRole("textbox", { name: "Name" })).toHaveValue("Panjo II");

  await press("Geschichte");
  await press("Verwerfen");
  expect(screen.queryByRole("textbox", { name: "Name" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Figur bearbeiten" })).not.toBeInTheDocument();
});
