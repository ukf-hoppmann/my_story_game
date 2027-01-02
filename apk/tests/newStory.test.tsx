// The four steps to a new story, with test doubles for plugins and backend.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { createDoubles } from "./doubles";

const option = (id: string) => ({ id, description: "" });
const category = (id: string, ...options: string[]) => ({ id, default_option_id: options[0], options: options.map(option) });
const catalog = {
  package_id: "p",
  package_version: "1",
  categories: [
    category("genre", "fantasy", "western"),
    category("tone", "balanced", "dark"),
    category("content_profile", "teen", "family"),
    category("perspective", "first_person", "second_person"),
    category("player_agency", "strict", "guided"),
    category("prose_style", "balanced", "concise", "descriptive"),
    category("pacing", "balanced", "slow"),
    category("length", "standard", "long"),
    category("consequence", "balanced", "forgiving"),
    category("challenge", "balanced", "narrative"),
  ],
};
const profile = { age: "", gender: "", appearance: "", background: "", traits: "", abilities: "" };
const entity = (id: string, kind: string, label: string) => ({
  id,
  kind,
  label,
  description: "",
  actor: null,
  conditions: [],
  aliases: [],
  profile: kind === "character" ? profile : null,
});
const proposal = {
  proposal_id: "prop-1",
  continuation: { narration: "Die Lichter flackern." },
  world: {
    facts: [],
    goals: [],
    relations: [],
    actor_knowledge: [],
    entities: [entity("c1", "character", "Offizier"), entity("c2", "character", "Panjo"), entity("i1", "item", "Scanner")],
  },
  suggested_player_entity_ids: ["c1"],
  suggested_title: "Sektor Vier G",
  main_quest: { title: "Das Echo", description: "Finde es.", stages: [{ text: "Suchen", target: 1 }] },
};
const game = {
  schema_version: 1,
  game_run: {
    id: "r9",
    name: "Sektor Vier G",
    status: "active",
    current_revision: 1,
    members: [],
    created_at: "2027-01-01T10:00:00Z",
    updated_at: "2027-01-01T10:00:00Z",
  },
  game_state: {
    revision: 1,
    configuration: { quests_enabled: true },
    world: proposal.world,
    story: {
      initialization: { prompt: "p", narration: "Die Lichter flackern.", completed_at: "2027-01-01T10:00:00Z" },
      turns: [],
      summaries: [],
      current_turn_sequence: 0,
    },
  },
  continuation_options: [],
};

let requests: { method: string; path: string; body: any }[];
let refuseProposal: boolean;
let hold: Promise<void> | null;

beforeEach(() => {
  localStorage.clear();
  requests = [];
  refuseProposal = false;
  hold = null;
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = new URL(url).pathname.replace("/api/v1", "");
    const method = init.method ?? "GET";
    requests.push({ method, path, body: init.body && JSON.parse(init.body as string) });
    if (path === "/runs/proposals") {
      await hold;
      if (refuseProposal) {
        return new Response(JSON.stringify({ error: "model_failed", detail: "Das Modell schweigt." }), { status: 502 });
      }
    }
    const body: Record<string, unknown> = {
      "GET /session": { authenticated: true, username: "Alex", is_admin: false },
      "GET /runs": { runs: [] },
      "GET /prompt-profile": catalog,
      "POST /runs/proposals": proposal,
      "POST /runs": game,
      "POST /runs/r9/playthroughs": game,
      "GET /runs/r9": game,
    };
    const found = body[`${method} ${path}`];
    return found
      ? new Response(JSON.stringify(found), { status: 200 })
      : new Response(JSON.stringify({ error: "not_found", detail: "nein" }), { status: 404 });
  });
});

afterEach(() => vi.unstubAllGlobals());

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const press = (name: string | RegExp) => userEvent.click(button(name));
const heading = (name: string) => screen.findByRole("heading", { level: 1, name });
const sent = (path: string) => requests.filter((request) => request.method === "POST" && request.path === path);

async function openNewStory() {
  const doubles = createDoubles({ stored: "token-1" });
  const app = createApp(doubles.dependencies);
  render(<App {...app} />);
  await act(() => app.controller.start());
  await userEvent.click(await screen.findByRole("button", { name: "Neue Geschichte" }));
  await screen.findByRole("button", { name: "Fantasy" });
  return { ...doubles, ...app };
}

async function toStyle() {
  await press("Weiter");
  await userEvent.type(screen.getByRole("textbox", { name: "Prämisse" }), "Ein Schiff treibt.");
  await press("Weiter");
  await heading("Erzählstil");
}

async function toProposal() {
  await toStyle();
  await press("Vorschlag erstellen");
  await heading("Vorschlag");
}

test("the four steps lead to a new story, and back from it to the library", async () => {
  const { pressBack } = await openNewStory();
  await press(/^Ton/);
  await press("Dark");
  await press("Western");
  await toStyle();
  await press(/Episch/);
  await press("Vorschlag erstellen");
  await heading("Vorschlag");

  expect(screen.getByText("Die Lichter flackern.")).toBeInTheDocument();
  expect(screen.getByRole("textbox", { name: "Name der Geschichte" })).toHaveValue("Sektor Vier G");
  expect(sent("/runs/proposals")[0].body).toMatchObject({
    initial_prompt: "Ein Schiff treibt.",
    control_mode: "player",
    quests_enabled: true,
    prompt_profile: { genre: "western", tone: "dark", pacing: "slow", length: "long" },
  });

  await press("Beginnen");
  await screen.findByRole("heading", { name: "Sektor Vier G" });
  expect(sent("/runs")[0].body.proposal_id).toBe("prop-1");
  expect(sent("/runs/r9/playthroughs")).toHaveLength(1);

  act(pressBack);
  expect(await screen.findByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
  await press("Neue Geschichte");
  await heading("Welt");
});

test("the premise and the name are asked for, with the reason beside Weiter", async () => {
  await openNewStory();
  await press("Weiter");

  expect(button("Weiter")).toBeDisabled();
  expect(screen.getByText("Beschreibe zuerst deine Prämisse.")).toBeInTheDocument();
  await userEvent.type(screen.getByRole("textbox", { name: "Prämisse" }), "Ein Schiff.");
  await userEvent.type(screen.getByRole("textbox", { name: "Wer bist du?" }), "Mutig.");
  expect(button("Weiter")).toBeDisabled();
  expect(screen.getByText(/Gib deiner Figur einen Namen/)).toBeInTheDocument();
  await userEvent.type(screen.getByRole("textbox", { name: "Name" }), "Mira");
  expect(button("Weiter")).toBeEnabled();
});

test("the profile has its own page, which back closes", async () => {
  const { pressBack } = await openNewStory();
  await press("Weiter");
  await userEvent.type(screen.getByRole("textbox", { name: "Name" }), "Mira");
  await press(/^Steckbrief/);
  await userEvent.type(screen.getByRole("textbox", { name: "Alter" }), "30");

  act(pressBack);

  expect(await heading("Figur & Prämisse")).toBeInTheDocument();
  expect(button(/^Steckbrief/)).toHaveTextContent("Ausgefüllt");
});

test("the director gets several characters and can remove one", async () => {
  await openNewStory();
  await press("Weiter");
  await userEvent.type(screen.getByRole("textbox", { name: "Prämisse" }), "Ein Schiff.");
  await press("Regie");
  await press("Weitere Figur hinzufügen");
  await press("Weitere Figur hinzufügen");
  const names = screen.getAllByRole("textbox", { name: "Name" });
  await userEvent.type(names[0], "Mira");
  await userEvent.type(names[2], "Tarek");
  await userEvent.click(screen.getAllByRole("button", { name: "Entfernen" })[1]);
  await press("Weiter");
  await press(/Eigene Kombination/);
  await press(/^Länge/);
  await press("Long");
  await userEvent.click(screen.getByRole("checkbox", { name: "Quests" }));
  await press("Vorschlag erstellen");

  expect(sent("/runs/proposals")[0].body).toMatchObject({
    control_mode: "director",
    quests_enabled: false,
    controllable_characters: [{ name: "Mira" }, { name: "Tarek" }],
    prompt_profile: { length: "long" },
  });
});

test("the proposal can be changed before the story begins", async () => {
  const { pressBack } = await openNewStory();
  await toProposal();
  expect(screen.getByText("Das Echo")).toBeInTheDocument();

  await press("Hauptquest bearbeiten");
  await userEvent.clear(screen.getByRole("textbox", { name: "Titel" }));
  expect(button("Fertig")).toBeInTheDocument();
  act(pressBack);
  expect(button("Beginnen")).toBeDisabled();
  expect(screen.getByText(/Gib der Hauptquest einen Titel/)).toBeInTheDocument();
  await press("Hauptquest bearbeiten");
  await userEvent.type(screen.getByRole("textbox", { name: "Titel" }), "Neu");
  await press("Fertig");

  await press("Angaben zu Panjo");
  await userEvent.type(screen.getByRole("textbox", { name: "Beschreibung" }), "Still.");
  await press("Fertig");

  const panjo = screen.getByRole("group", { name: "Panjo" });
  await userEvent.click(within(panjo).getByRole("button", { name: "Spieler" }));
  const officer = screen.getByRole("group", { name: "Offizier" });
  await userEvent.click(within(officer).getByRole("button", { name: "Entfernen" }));
  await press(/^Scanner/);
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Entfernen" }));
  await press("Beginnen");
  await screen.findByRole("heading", { name: "Sektor Vier G" });

  expect(sent("/runs")[0].body).toMatchObject({
    main_quest: { title: "Neu" },
    character_decisions: [
      { entity_id: "c1", role: "npc", removed: true },
      { entity_id: "c2", role: "player", removed: false, description: "Still." },
    ],
    item_decisions: [{ entity_id: "i1", removed: true }],
  });
});

test("without a player the story cannot begin; regenerating asks again", async () => {
  await openNewStory();
  await toProposal();
  await userEvent.click(within(screen.getByRole("group", { name: "Offizier" })).getByRole("button", { name: "NPC" }));

  expect(button("Beginnen")).toBeDisabled();
  expect(screen.getByText("Wähle eine Figur als Spieler, bevor du beginnst.")).toBeInTheDocument();

  await press("Neu generieren");
  expect(sent("/runs/proposals")).toHaveLength(2);
  expect(button("Beginnen")).toBeEnabled();
});

test("while the proposal is made, nothing is sent twice and back waits", async () => {
  const { pressBack } = await openNewStory();
  await toStyle();
  let release = () => {};
  hold = new Promise((resolve) => (release = resolve));

  await press("Vorschlag erstellen");
  expect(button("Erstelle Vorschlag …")).toBeDisabled();
  expect(screen.getByRole("status")).toHaveTextContent("Das kann eine Weile dauern.");
  act(pressBack);
  expect(screen.getByRole("heading", { level: 1, name: "Erzählstil" })).toBeInTheDocument();

  await act(async () => release());
  await heading("Vorschlag");
  expect(sent("/runs/proposals")).toHaveLength(1);
});

test("a refused proposal says why and keeps the draft", async () => {
  await openNewStory();
  await toStyle();
  refuseProposal = true;

  await press("Vorschlag erstellen");

  expect(await screen.findByText("Fehler: Das Modell schweigt.")).toBeInTheDocument();
  expect(button("Vorschlag erstellen")).toBeEnabled();
});

test("back goes one step, and leaving asks; the draft stays until discarded", async () => {
  const { pressBack } = await openNewStory();
  await toProposal();

  act(pressBack);
  await heading("Erzählstil");
  act(pressBack);
  await heading("Figur & Prämisse");
  act(pressBack);
  await heading("Welt");
  act(pressBack);
  expect(screen.getByRole("dialog", { name: "Neue Geschichte verlassen?" })).toBeInTheDocument();
  act(pressBack);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

  act(pressBack);
  await press(/^Entwurf behalten/);
  await screen.findByRole("heading", { name: "Geschichten" });
  await press("Neue Geschichte");
  await press("Weiter");
  expect(screen.getByRole("textbox", { name: "Prämisse" })).toHaveValue("Ein Schiff treibt.");

  act(pressBack);
  await press("Zurück");
  await press(/^Entwurf verwerfen/);
  await screen.findByRole("heading", { name: "Geschichten" });
  await press("Neue Geschichte");
  await press("Weiter");
  expect(screen.getByRole("textbox", { name: "Prämisse" })).toHaveValue("");
});

test("an untouched draft is left without a question", async () => {
  const { pressBack } = await openNewStory();

  act(pressBack);

  expect(await screen.findByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
});
