// The pages „Ziele“, „Chronik“ and „Stil“ of a game.
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { createDoubles } from "./doubles";

const quest = {
  id: "g1",
  kind: "main",
  title: "Das Echo im Leeren",
  description: "Finde heraus, was dort ist.",
  status: "open",
  started_at: null,
  ended_at: null,
  stages: [
    { text: "Spuren finden", target: 3, entries: [{ name: "Signal", counted_at: 2 }] },
    { text: "Verbündete gewinnen", target: 2, entries: [] },
  ],
};
const ended = { ...quest, id: "g0", title: "Der Antrieb", status: "completed", ended_at: 2, stages: [{ text: "x", target: 1, entries: [] }] };

const options = (...ids: string[]) => ids.map((id) => ({ id, description: `${id}.` }));
const category = (id: string, ...ids: string[]) => ({ id, default_option_id: ids[0], options: options(...ids) });
const catalog = {
  categories: [
    category("genre", "fantasy", "science_fiction"),
    category("tone", "serious", "light"),
    category("content_profile", "teen"),
    category("perspective", "third_person"),
    category("player_agency", "guided"),
    category("prose_style", "balanced", "concise"),
    category("pacing", "balanced", "fast"),
    category("length", "standard", "short"),
    category("consequence", "balanced", "harsh"),
    category("challenge", "balanced", "demanding"),
  ],
};
const profile = {
  control_mode: "player",
  genre: "fantasy",
  content_profile: "teen",
  perspective: "third_person",
  player_agency: "guided",
  prose_style: "balanced",
  pacing: "balanced",
  length: "standard",
  consequence: "balanced",
  challenge: "balanced",
};

let goals: unknown[];
let requests: { method: string; path: string; body: unknown }[];
let summaries: boolean;

const game = () => ({
  schema_version: 1,
  game_run: {
    id: "r1",
    name: "Sektor Vier G",
    status: "active",
    current_revision: 3,
    members: [{ issuer: "i", subject: "s", game_role: "owner", controlled_entity_ids: [] }],
    created_at: "2027-01-01T10:00:00Z",
    updated_at: "2027-01-01T10:00:00Z",
  },
  game_state: {
    revision: 3,
    configuration: { quests_enabled: true, language: "de", prompt_profile: profile },
    world: { facts: [], entities: [], goals, relations: [], actor_knowledge: [] },
    story: {
      initialization: { prompt: "p", narration: "Das Schiff trieb.", completed_at: "2027-01-01T10:00:00Z" },
      turns: [],
      summaries: summaries
        ? [
            { through_sequence: 1, text: "Der Antrieb fällt aus." },
            { through_sequence: 2, text: "Das Signal kommt näher." },
          ]
        : [],
      current_turn_sequence: 2,
    },
  },
  continuation_options: [],
});

beforeEach(() => {
  localStorage.clear();
  goals = [quest, ended];
  requests = [];
  summaries = true;
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = new URL(url).pathname.replace("/api/v1", "");
    requests.push({ method: init.method ?? "GET", path, body: init.body && JSON.parse(init.body as string) });
    const body: Record<string, unknown> = {
      "/session": { authenticated: true, username: "Alex", is_admin: false },
      "/runs": {
        runs: [{ id: "r1", name: "Sektor Vier G", status: "active", current_revision: 3, game_role: "owner", updated_at: "2027-01-01T10:00:00Z" }],
      },
      "/runs/r1": game(),
      "/prompt-profile": catalog,
      "/settings/world-tracking": { enabled: true },
      "/runs/r1/goals/g1/abandon": game().game_state,
      "/runs/r1/goals/g1/stages": game().game_state,
      "/runs/r1/main-quest/proposals": { title: "Die Glocke", description: "Berge sie.", stages: [{ text: "Tauchen", target: 1 }] },
      "/runs/r1/goals/g1/check": { outcome: "open", counted: [], quote: null, game_state: game().game_state },
    };
    const found = body[path];
    return found !== undefined
      ? new Response(JSON.stringify(found), { status: 200 })
      : new Response(JSON.stringify({ error: "not_found", detail: "nein" }), { status: 404 });
  });
});

afterEach(() => vi.unstubAllGlobals());

const click = (name: string | RegExp) => userEvent.click(screen.getByRole("button", { name }));
const tab = (name: string) => within(screen.getByRole("navigation", { name: "Spiel" })).getByRole("button", { name });

async function openPage(name: string) {
  const doubles = createDoubles({ stored: "token-1" });
  const app = createApp(doubles.dependencies);
  render(<App {...app} />);
  await act(() => app.controller.start());
  await userEvent.click(await screen.findByRole("button", { name: /Sektor Vier G/ }));
  await screen.findByRole("heading", { name: "Sektor Vier G" });
  await userEvent.click(tab(name));
  return doubles;
}

const posted = (end: string) => requests.filter((request) => request.method !== "GET" && request.path.endsWith(end));

test("the open quest shows its stages, and a counted entry can be taken back", async () => {
  await openPage("Ziele");

  expect(screen.getByText("1 von 3")).toBeInTheDocument();
  await click(/Spuren finden/);

  expect(screen.getByText("Signal (Zug 2)")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "„Signal“ zählt nicht" })).toBeEnabled();
});

test("giving up asks with a sheet, not with the browser", async () => {
  const browser = vi.spyOn(window, "confirm");
  await openPage("Ziele");

  await click("Aufgeben");
  await click("Abbrechen");
  expect(posted("/abandon")).toHaveLength(0);

  await click("Aufgeben");
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Aufgeben" }));

  await waitFor(() => expect(posted("/abandon")).toHaveLength(1));
  expect(browser).not.toHaveBeenCalled();
});

test("the result of a check is still there after changing the page", async () => {
  await openPage("Ziele");
  await click("Noch mal prüfen");
  expect(await screen.findByText("Nichts Neues. Die Quest ist noch offen.")).toBeInTheDocument();

  await userEvent.click(tab("Chronik"));
  await userEvent.click(tab("Ziele"));

  expect(screen.getByText("Nichts Neues. Die Quest ist noch offen.")).toBeInTheDocument();
});

test("an ended quest opens and can be reopened once no main quest is open", async () => {
  goals = [ended];
  await openPage("Ziele");
  expect(screen.getByText("Gerade hast du keine Hauptquest.")).toBeInTheDocument();

  await click(/Der Antrieb/);

  expect(screen.getByRole("button", { name: "Wieder öffnen" })).toBeEnabled();
});

test("the chronicle shows every summary", async () => {
  await openPage("Chronik");

  expect(screen.getByText("Der Antrieb fällt aus.")).toBeInTheDocument();
  expect(screen.getByText("Das Signal kommt näher.")).toBeInTheDocument();
});

test("the buttons of „Stil“ appear with a change; leaving then asks first", async () => {
  const { pressBack } = await openPage("Stil");
  await screen.findByRole("switch", { name: "Quests" });
  expect(screen.queryByRole("button", { name: "Übernehmen" })).toBeNull();

  await click(/^Genre/);
  await click(/Science Fiction/);
  expect(screen.getByRole("button", { name: "Übernehmen" })).toBeEnabled();

  await userEvent.click(tab("Chronik"));
  await click("Weiter bearbeiten");
  expect(screen.getByRole("switch", { name: "Quests" })).toBeInTheDocument();

  act(pressBack);
  expect(screen.getByRole("dialog", { name: "Änderungen verwerfen?" })).toBeInTheDocument();
  act(pressBack);
  expect(screen.queryByRole("dialog")).toBeNull();

  await click("Zurück");
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Verwerfen" }));

  expect(await screen.findByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
});

test("discarding through the bar goes to the chosen page", async () => {
  await openPage("Stil");
  await userEvent.click(await screen.findByRole("button", { name: /Schnell/ }));

  await userEvent.click(tab("Chronik"));
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Verwerfen" }));

  expect(screen.getByText("Der Antrieb fällt aus.")).toBeInTheDocument();
});

test("stages are changed with a list from the bottom instead of a selection", async () => {
  await openPage("Ziele");
  await click("Etappen ändern");
  expect(screen.queryByRole("combobox")).toBeNull();

  await click("Anzahl für Etappe 2: 2");
  await userEvent.click(within(screen.getByRole("dialog", { name: "Anzahl für Etappe 2" })).getByRole("button", { name: "4" }));
  await click("Speichern");

  await waitFor(() => expect(posted("/stages")).toHaveLength(1));
  expect(posted("/stages")[0].body).toMatchObject({ base_revision: 3, stages: [{ target: 3 }, { target: 4, keeps: 1 }] });
});

test("the back button closes the editor of the stages first", async () => {
  const { pressBack } = await openPage("Ziele");
  await click("Etappen ändern");

  act(pressBack);

  expect(screen.queryByRole("button", { name: "Speichern" })).toBeNull();
  expect(screen.getByRole("button", { name: "Etappen ändern" })).toBeInTheDocument();
});

test("a proposed main quest is still there after changing the page", async () => {
  goals = [ended];
  await openPage("Ziele");
  await click("Neue Hauptquest starten");
  await screen.findByDisplayValue("Die Glocke");

  await userEvent.click(tab("Chronik"));
  await userEvent.click(tab("Ziele"));

  expect(screen.getByDisplayValue("Die Glocke")).toBeInTheDocument();
});

test("a story without summaries has an empty chronicle", async () => {
  summaries = false;
  await openPage("Chronik");

  expect(screen.getByText("Noch keine Zusammenfassung verfügbar.")).toBeInTheDocument();
});
