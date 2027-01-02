// The app's screens and flow, with test doubles for the plugins and the backend.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "react";
import { apiSlice } from "@web/api/apiSlice";
import { App } from "../src/app/App";
import { createApp } from "../src/app/createApp";
import { LOCK_AFTER_MS } from "../src/app/sessionController";
import { BACK, createDoubles } from "./doubles";

type Answer = { status: number; body: unknown } | "no network";

let answers: Record<string, Answer[]>;
const requests: { path: string; authorization: string | undefined; credentials: string | undefined }[] = [];

function answer(path: string, ...list: Answer[]) {
  answers[path] = list;
}

const session = (authenticated: boolean): Answer => ({
  status: 200,
  body: { authenticated, username: authenticated ? "Alex" : null, is_admin: false },
});

beforeEach(() => {
  localStorage.clear();
  answers = {};
  requests.length = 0;
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const path = new URL(url).pathname;
    const headers = init.headers as Record<string, string>;
    requests.push({ path, authorization: headers.Authorization, credentials: init.credentials });
    // The last answer stays.
    const list = answers[path] ?? [{ status: 204, body: null }];
    const next = list.length > 1 ? list.shift()! : list[0];
    if (next === "no network") throw new TypeError("Failed to fetch");
    return new Response(next.status === 204 ? null : JSON.stringify(next.body), { status: next.status });
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function open(stored: string | null = null, protect = false) {
  const doubles = createDoubles({ stored, protect });
  const app = createApp(doubles.dependencies);
  render(<App {...app} />);
  await act(() => app.controller.start());
  return { ...doubles, ...app };
}

/** Taps a button that starts a login. The window opens only after the
 *  challenge is computed, which the browser does outside of the test's turn. */
async function startLogin(button: string, { loginWindow }: ReturnType<typeof createDoubles>["dependencies"]) {
  const before = loginWindow.open.mock.calls.length;
  await userEvent.click(screen.getByRole("button", { name: button }));
  await waitFor(() => expect(loginWindow.open).toHaveBeenCalledTimes(before + 1));
}

test("signed out, the start page offers to sign in", async () => {
  const { dependencies } = await open();

  await startLogin("Anmelden", dependencies);

  expect(dependencies.loginWindow.open).toHaveBeenCalledWith(
    expect.stringMatching(/\/api\/v1\/auth\/login\?app_challenge=[A-Za-z0-9_-]{43}$/),
  );
});

test("coming back from the login shows the library and stores the session", async () => {
  answer("/api/v1/auth/app/session", { status: 200, body: { session_token: "t-1" } });
  answer("/api/v1/session", session(true));
  const { openUrl, stored, dependencies } = await open();
  await startLogin("Anmelden", dependencies);

  await act(async () => openUrl(`${BACK}?code=c-1`));

  expect(await screen.findByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
  expect(stored()).toBe("t-1");
  expect(requests.find((request) => request.path === "/api/v1/session")).toMatchObject({
    authorization: "Bearer t-1",
    credentials: "omit",
  });
});

test("a failed login says so and offers another try", async () => {
  const { openUrl, dependencies } = await open();
  await startLogin("Anmelden", dependencies);

  await act(async () => openUrl(`${BACK}?error=1`));

  expect(screen.getByRole("alert")).toHaveTextContent("Die Anmeldung hat nicht geklappt.");
  await startLogin("Erneut versuchen", dependencies);
});

test("signing out returns to the start page", async () => {
  answer("/api/v1/session", session(true));
  answer("/api/v1/auth/logout", { status: 200, body: { logout_url: "https://provider.example.com" } });
  const { stored } = await open("t-1");

  await userEvent.click(await screen.findByRole("button", { name: "Menü" }));
  await userEvent.click(screen.getByRole("button", { name: "Abmelden" }));

  expect(await screen.findByRole("button", { name: "Anmelden" })).toBeInTheDocument();
  expect(stored()).toBeNull();
});

test.each([
  ["a 401", { status: 401, body: { error: "unauthorized", detail: "no" } } as Answer],
  ["an answer naming nobody", session(false)],
])("%s removes the session and asks to sign in again", async (_name, response) => {
  answer("/api/v1/session", response);
  const { stored } = await open("t-1");

  expect(await screen.findByText("Bitte melde dich neu an.")).toBeInTheDocument();
  expect(stored()).toBeNull();
});

test.each([
  ["no connection", "no network" as Answer],
  ["a 503", { status: 503, body: { error: "persistence_unavailable", detail: "no" } } as Answer],
])("%s keeps the session", async (_name, response) => {
  answer("/api/v1/session", response);
  const { stored } = await open("t-1");

  expect(await screen.findByRole("status")).toBeInTheDocument();
  expect(screen.queryByText("Bitte melde dich neu an.")).not.toBeInTheDocument();
  expect(stored()).toBe("t-1");
});

test("without a network the app says so, and recovers", async () => {
  const online = vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  await open();

  expect(screen.getByRole("status")).toHaveTextContent("Kein Netz.");

  online.mockReturnValue(true);
  act(() => void window.dispatchEvent(new Event("online")));
  expect(screen.getByRole("button", { name: "Anmelden" })).toBeInTheDocument();
});

test("a sleeping backend is announced, then reported as unreachable", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  try {
    answer("/api/v1/session", "no network");
    await open("t-1");

    await act(() => vi.advanceTimersByTimeAsync(10_000));
    expect(screen.getByRole("status")).toHaveTextContent("Server startet …");

    await act(() => vi.advanceTimersByTimeAsync(70_000));
    expect(screen.getByRole("status")).toHaveTextContent("Der Server ist nicht erreichbar.");

    answer("/api/v1/session", session(true));
    await act(async () => screen.getByRole("button", { name: "Erneut versuchen" }).click());
    await act(() => vi.advanceTimersByTimeAsync(1_000));
    expect(screen.getByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
  } finally {
    vi.useRealTimers();
  }
});

describe("the lock", () => {
  const LONG = LOCK_AFTER_MS + 1;

  async function locked() {
    answer("/api/v1/session", session(true));
    const opened = await open("t-1", true);
    const content = await screen.findByRole("heading", { name: "Geschichten" });
    opened.dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
    await act(async () => opened.away(LONG));
    requests.length = 0;
    return { ...opened, content };
  }

  test("covers the screens, which come back as they were", async () => {
    const { content, dependencies } = await locked();

    expect(screen.getByText("Willkommen zurück")).toBeInTheDocument();
    expect(screen.getByText("Finger auf den Sensor legen")).toBeInTheDocument();
    expect(content.closest("[inert]")).not.toBeNull();

    dependencies.vault.load.mockResolvedValue({ status: "ready", token: "t-1" });
    await userEvent.click(screen.getByRole("button", { name: "Mit Fingerabdruck entsperren" }));

    expect(screen.queryByText("Willkommen zurück")).not.toBeInTheDocument();
    // The same element: nothing was built anew.
    expect(screen.getByRole("heading", { name: "Geschichten" })).toBe(content);
    expect(content.closest("[inert]")).toBeNull();
  });

  test("sends nothing to the backend, and the session stays", async () => {
    const { store, stored } = await locked();

    await act(async () => void store.dispatch(apiSlice.endpoints.session.initiate(undefined, { forceRefetch: true })));

    expect(requests).toEqual([]);
    expect(stored()).toBe("t-1");
    expect(screen.queryByText("Bitte melde dich neu an.")).not.toBeInTheDocument();
  });

  test("offers the password instead", async () => {
    answer("/api/v1/auth/app/session", { status: 200, body: { session_token: "t-2" } });
    const { dependencies, openUrl, stored } = await locked();

    await startLogin("Mit Passwort anmelden", dependencies);
    await act(async () => openUrl(`${BACK}?code=c-2`));

    // The old screens stay behind the lock: wait for it to go first.
    await waitFor(() => expect(screen.queryByText("Willkommen zurück")).not.toBeInTheDocument());
    expect(await screen.findByRole("heading", { name: "Geschichten" })).toBeInTheDocument();
    expect(stored()).toBe("t-2");
    expect(requests.find((request) => request.path === "/api/v1/auth/app/session")?.authorization).toBeUndefined();
    expect(requests.find((request) => request.path === "/api/v1/session")?.authorization).toBe("Bearer t-2");
  });
});
