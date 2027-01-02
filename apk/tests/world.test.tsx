// The page „Welt": list, detail pages, the way back, and editing a figure.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { createDoubles } from "./doubles";

const visibility = { scope: "public", actor_id: null };
const entity = (id: string, kind: string, label: string, extra = {}) => ({
  id, kind, label, description: "", actor: null, conditions: [], aliases: [], ...extra,
});
const link = (source_id: string, target_id: string, kind: string, extra = {}) => ({
  id: `${source_id}-${kind}-${target_id}`, source_id, target_id, kind, visibility, quantity: null, description: null, ...extra,
});

const document_ = () => ({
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
        entity("mira", "character", "Mira", {
          description: "Wissenschaftsoffizier", actor: { role: "player" }, aliases: ["Doktor"],
          conditions: [{ name: "müde", description: "seit der Nachtwache" }],
          profile: { age: "34", gender: "female", appearance: "", background: "", traits: "", abilities: "" },
        }),
        entity("panjo", "character", "Panjo", { actor: { role: "npc" } }),
        entity("bridge", "location", "Brücke"),
        entity("key", "item", "Schlüssel"),
        entity("crew", "faction", "Die Wache"),
        entity("old", "character", "Der Lotse", { inactive_at: 2 }),
      ],
      links: [
        link("mira", "bridge", "located_in"),
        link("mira", "key", "possesses", { quantity: 2, description: "am Gürtel" }),
      ],
      facts: [
        { id: "f1", statement: "Das Tor ist versiegelt.", visibility, subject_id: "bridge" },
        { id: "f2", statement: "Die Karte war falsch.", visibility, subject_id: null, inactive_at: 2 },
      ],
      knowledge: [{ actor_id: "mira", fact_id: "f1", learned_at: 1, forgotten_at: null }],
      rules: [{ id: "w1", statement: "Niemand fliegt allein.", visibility }],
      goals: [],
      scene_location_ids: ["bridge"],
    },
    story: {
      initialization: { prompt: "p", narration: "Das Schiff trieb.", completed_at: "2027-01-01T10:00:00Z" },
      turns: [], summaries: [], current_turn_sequence: 2,
    },
  },
  continuation_options: [],
});

let game: ReturnType<typeof document_>;
let sent: unknown[];
let trackingOn: boolean;

beforeEach(() => {
  localStorage.clear();
  game = document_();
  sent = [];
  trackingOn = true;
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = new URL(url).pathname.replace("/api/v1", "");
    if (init.method === "PATCH" || init.method === "PUT") {
      sent.push(JSON.parse(init.body as string));
      return new Response(JSON.stringify(game.game_state), { status: 200 });
    }
    const body: Record<string, unknown> = {
      "/session": { authenticated: true, username: "Alex", is_admin: false },
      "/runs": { runs: [{ id: "r1", name: "Sektor Vier G", status: "active", current_revision: 3, game_role: "owner", updated_at: "2027-01-01T10:00:00Z" }] },
      "/runs/r1": game,
      "/settings/world-tracking": { enabled: trackingOn },
    };
    return path in body
      ? new Response(JSON.stringify(body[path]), { status: 200 })
      : new Response(JSON.stringify({ error: "not_found", detail: "nein" }), { status: 404 });
  });
});

afterEach(() => vi.unstubAllGlobals());

async function openWorld() {
  const doubles = createDoubles({ stored: "token-1" });
  const app = createApp(doubles.dependencies);
  render(<App {...app} />);
  await act(() => app.controller.start());
  await userEvent.click(await screen.findByRole("button", { name: /Sektor Vier G/ }));
  await userEvent.click(await screen.findByRole("button", { name: "Welt" }));
  return doubles;
}

const press = (name: RegExp | string) => userEvent.click(screen.getByRole("button", { name }));
const title = () => screen.getByRole("heading", { level: 2 }).textContent;
const section = (name: RegExp) => screen.getByRole("heading", { name }).closest("section")!;

test("the list shows the figures, who is here, and what is history", async () => {
  await openWorld();

  const mira = screen.getByRole("button", { name: /Mira/ });
  expect(mira).toHaveTextContent("Du");
  expect(mira).toHaveTextContent("Wissenschaftsoffizier");
  expect(mira).toHaveTextContent("Hier");
  expect(screen.getByRole("button", { name: /Panjo/ })).not.toHaveTextContent("Hier");
  expect(screen.getByRole("heading", { name: "Wesen & Gruppen" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Lotse/ })).not.toBeInTheDocument();
  expect(screen.getByText("Der Lotse").closest("details")).toHaveTextContent("seit Zug 2");
});

test("a detail page holds everything about the entry", async () => {
  await openWorld();
  await press(/Mira/);

  expect(title()).toBe("Mira");
  for (const text of ["Spieler", "auch: Doktor", "Wissenschaftsoffizier", "34", "weiblich", "müde", "seit der Nachtwache"]) {
    expect(screen.getByText(text)).toBeInTheDocument();
  }
  expect(section(/Beziehungen/)).toHaveTextContent("besitzt");
  expect(section(/Beziehungen/)).toHaveTextContent("×2");
  expect(section(/Beziehungen/)).toHaveTextContent("am Gürtel");
  expect(section(/^Wissen/)).toHaveTextContent("Das Tor ist versiegelt.");
  expect(section(/^Wissen/)).toHaveTextContent("gelernt Zug 1");
});

test("back leads to the former entry and at last to the list", async () => {
  const { pressBack } = await openWorld();
  await press("Orte");
  await press(/Brücke/);
  await press(/befindet.*Mira/);
  await press(/besitzt.*Schlüssel/);
  expect(title()).toBe("Schlüssel");

  act(pressBack);
  expect(title()).toBe("Mira");
  act(pressBack);
  expect(title()).toBe("Brücke");
  act(pressBack);
  expect(screen.getByRole("button", { name: "Orte" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: /Brücke/ })).toBeInTheDocument();
});

test("who knows what: per fact the figures, per figure the facts", async () => {
  await openWorld();
  await press("Fakten");
  expect(screen.getByText("Niemand fliegt allein.")).toBeInTheDocument();
  expect(screen.getByText("Die Karte war falsch.").closest("details")).not.toBeNull();

  await press(/Das Tor ist versiegelt/);
  expect(section(/Betrifft/)).toHaveTextContent("Brücke");
  expect(section(/^Wissen/)).toHaveTextContent("seit Zug 1");

  await userEvent.click(within(section(/^Wissen/)).getByRole("button", { name: /Mira/ }));
  expect(title()).toBe("Mira");
});

test("the hint shows while the world is not tracked", async () => {
  trackingOn = false;
  await openWorld();

  expect(await screen.findByRole("note")).toHaveTextContent("Welt-Tracking ist deaktiviert");
});

test("a figure is changed and saved", async () => {
  await openWorld();
  await press(/Mira/);
  await press("Figur bearbeiten");

  await userEvent.type(screen.getByRole("textbox", { name: "Aussehen" }), "groß");
  await press("Speichern");

  expect(await screen.findByRole("button", { name: "Figur bearbeiten" })).toBeInTheDocument();
  expect(sent).toEqual([expect.objectContaining({ base_revision: 3, profile: expect.objectContaining({ appearance: "groß" }) })]);
});

test("leaving the editor with changes asks first, without changes not", async () => {
  const { pressBack } = await openWorld();
  await press(/Mira/);
  await press("Figur bearbeiten");
  act(pressBack);
  expect(screen.queryByRole("textbox", { name: "Aussehen" })).not.toBeInTheDocument();
  expect(title()).toBe("Mira");

  await press("Figur bearbeiten");
  await userEvent.type(screen.getByRole("textbox", { name: "Aussehen" }), "groß");
  act(pressBack);
  expect(screen.getByRole("dialog", { name: "Änderungen verwerfen?" })).toBeInTheDocument();
  act(pressBack);
  expect(screen.getByRole("textbox", { name: "Aussehen" })).toHaveValue("groß");

  await press("Abbrechen");
  await press("Verwerfen");
  expect(screen.queryByRole("textbox", { name: "Aussehen" })).not.toBeInTheDocument();
  expect(sent).toEqual([]);
});
