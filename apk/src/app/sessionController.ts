// Signing in and out of the app, and the lock over a guarded session. Nothing here writes to a log or reports an
// error: the token must not reach either.
import type { AppLinks } from "../native/appLinks";
import type { AppState } from "../native/appState";
import type { LoginWindow } from "../native/loginWindow";
import type { SessionVault } from "../native/sessionVault";
import { parseLoginReturn, type LoginReturn } from "./loginReturn";
import type { PendingLogin } from "./pendingLogin";

export type SessionState =
  /** Reading the stored session or exchanging a code. */
  | { status: "starting" }
  | { status: "signedOut"; notice?: "loginFailed" | "expired" }
  /** The browser window is open. */
  | { status: "signingIn" }
  /** The user has to unlock; the token is not in memory meanwhile. Signing in
   *  with the password instead happens on the same screen. */
  | { status: "locked"; exchanging?: true; notice?: "loginFailed" }
  | { status: "signedIn" }
  | { status: "signingOut" };

export interface SessionDependencies {
  vault: SessionVault;
  loginWindow: LoginWindow;
  appLinks: AppLinks;
  appState: AppState;
  /** Milliseconds, for measuring the time in the background. */
  now: () => number;
  pending: PendingLogin;
  createVerifier: () => string;
  challengeOf: (verifier: string) => Promise<string>;
  backendUrl: () => string;
  redeem: (code: string, verifier: string) => Promise<{ session_token: string }>;
  endSession: () => Promise<unknown>;
  /** Forgets what was loaded or typed for the user. */
  clearData: () => void;
}

export interface SessionController {
  state(): SessionState;
  subscribe(listener: () => void): () => void;
  /** null while signed out or locked. */
  token(): string | null;
  /** The token for a request to the backend. Throws while locked, so that no
   *  request leaves without it and counts as a refused session. */
  requestToken(): string | null;
  /** Which signed-in screens to keep, also behind the lock; null: none. The
   *  number changes when another login replaces the session. */
  view(): number | null;
  start(): Promise<void>;
  /** Asks the user to unlock the stored session. */
  unlock(): Promise<void>;
  signIn(): Promise<void>;
  signOut(): Promise<void>;
  /** The backend refused the session. */
  expire(): Promise<void>;
}

/** Longer than this in the background locks a guarded session. */
export const LOCK_AFTER_MS = 15 * 60_000;

const LOGOUT_WAIT_MS = 10_000;

/** Only what can stand in a header: anything else would show up in the error
 *  the browser raises for it. */
const USABLE_TOKEN = /^[\x21-\x7e]+$/;

export function createSessionController(dependencies: SessionDependencies): SessionController {
  const { vault, loginWindow, appLinks, appState, pending } = dependencies;
  let state: SessionState = { status: "starting" };
  let token: string | null = null;
  const listeners = new Set<() => void>();
  // The same address can arrive twice: as launch address and as event.
  const handled = new Set<string>();

  // Whether unlocking is needed to read the stored session.
  let guarded = false;
  // Whether the signed-in screens exist, and for which login.
  let mounted = false;
  let logins = 0;
  let awaySince: number | null = null;
  // True only while the exchange of a login builds its request.
  let exchangeStarting = false;

  function show(next: SessionState): void {
    state = next;
    if (next.status === "signedIn") mounted = true;
    else if (next.status !== "locked") mounted = false;
    listeners.forEach((listener) => listener());
  }

  async function askWhetherGuarded(): Promise<void> {
    guarded = await vault.needsUnlock().catch(() => false);
  }

  async function discard(): Promise<void> {
    token = null;
    guarded = false;
    dependencies.clearData();
    await vault.clear().catch(() => {});
  }

  async function forget(): Promise<void> {
    pending.clear();
    await discard();
  }

  async function unlock(): Promise<void> {
    if (state.status !== "locked" || state.exchanging) return;
    const stored = await vault.load().catch(() => ({ status: "cancelled" }) as const);
    // A login may have taken over while the system was asking.
    if (state.status !== "locked" || state.exchanging || stored.status === "cancelled") return;
    if (stored.status === "ready" && USABLE_TOKEN.test(stored.token)) {
      token = stored.token;
      show({ status: "signedIn" });
    } else {
      show(stored.status === "none" ? { status: "signedOut" } : { status: "signedOut", notice: "expired" });
      await forget();
    }
  }

  function lockAfterBackground(active: boolean): void {
    if (!active) {
      // Only a signed-in app can lock; the login window is opened from others.
      awaySince = state.status === "signedIn" ? (awaySince ?? dependencies.now()) : null;
      return;
    }
    if (awaySince === null) return;
    const away = dependencies.now() - awaySince;
    awaySince = null;
    // A clock set back locks as well.
    if (state.status !== "signedIn" || !guarded || (away >= 0 && away <= LOCK_AFTER_MS)) return;
    token = null;
    show({ status: "locked" });
    void unlock();
  }

  async function finishLogin(url: string, result: LoginReturn, verifier: string): Promise<void> {
    handled.add(url);
    const locked = state.status === "locked";
    const failed = (): SessionState => {
      if (locked) return { status: "locked", notice: "loginFailed" };
      return token ? { status: "signedIn" } : { status: "signedOut", notice: "loginFailed" };
    };
    let session: string | null = null;
    if (result.kind === "code") {
      // Behind the lock the screens stay until the new session stands.
      show(locked ? { status: "locked", exchanging: true } : { status: "starting" });
      try {
        exchangeStarting = true;
        let exchange: Promise<{ session_token: string }>;
        try {
          exchange = dependencies.redeem(result.code, verifier);
        } finally {
          exchangeStarting = false;
        }
        const { session_token } = await exchange;
        if (!USABLE_TOKEN.test(session_token)) throw new Error("unusable session");
        await vault.save(session_token);
        await askWhetherGuarded();
        session = session_token;
      } catch {
        // Stays with what was there before.
      }
    }
    pending.clear();
    await loginWindow.close();
    if (session === null) {
      show(failed());
      return;
    }
    // Nothing is awaited from here on: no screen of the old login may load
    // anything between forgetting its data and being replaced.
    dependencies.clearData();
    token = session;
    logins += 1;
    show({ status: "signedIn" });
  }

  /** Ignores everything but the way back of the running login. */
  async function receive(url: string): Promise<void> {
    const result = parseLoginReturn(url);
    const verifier = pending.verifier();
    if (!result || !verifier || handled.has(url)) return;
    await finishLogin(url, result, verifier);
  }

  return {
    state: () => state,
    token: () => token,
    requestToken() {
      if (state.status === "locked" && !exchangeStarting) throw new Error("locked");
      return token;
    },
    view: () => (mounted ? logins : null),
    unlock,
    subscribe(listener) {
      listeners.add(listener);
      return () => void listeners.delete(listener);
    },

    async start() {
      appLinks.onOpen((url) => void receive(url));
      loginWindow.onClosed(() => {
        // The verifier stays: Android may report the window closed just before
        // it delivers the way back.
        if (state.status === "signingIn") show(token ? { status: "signedIn" } : { status: "signedOut" });
      });
      appState.onChange(lockAfterBackground);
      await askWhetherGuarded();
      let unreadable = false;
      if (guarded) {
        show({ status: "locked" });
      } else {
        const stored = await vault.load().catch(() => ({ status: "none" }) as const);
        unreadable = stored.status === "unreadable";
        if (unreadable) await discard();
        else if (stored.status === "ready" && !token && USABLE_TOKEN.test(stored.token)) token = stored.token;
        // Reading may have moved the session under the screen lock.
        await askWhetherGuarded();
      }
      const launchUrl = await appLinks.launchUrl().catch(() => undefined);
      if (launchUrl) await receive(launchUrl);
      // An exchange that began meanwhile decides for itself.
      if (handled.size > 0) return;
      if (state.status === "locked") await unlock();
      else if (state.status === "starting") {
        if (token) show({ status: "signedIn" });
        else show(unreadable ? { status: "signedOut", notice: "expired" } : { status: "signedOut" });
      }
    },

    async signIn() {
      const verifier = dependencies.createVerifier();
      pending.start(verifier);
      // From the lock the screen stays; only an old notice goes.
      const locked = state.status === "locked";
      show(locked ? { status: "locked" } : { status: "signingIn" });
      try {
        const challenge = await dependencies.challengeOf(verifier);
        await loginWindow.open(`${dependencies.backendUrl()}/api/v1/auth/login?app_challenge=${challenge}`);
      } catch {
        pending.clear();
        show(locked ? { status: "locked", notice: "loginFailed" } : { status: "signedOut", notice: "loginFailed" });
      }
    },

    async signOut() {
      if (state.status !== "signedIn") return;
      show({ status: "signingOut" });
      // The token goes in any case, also without an answer.
      let timer: ReturnType<typeof setTimeout> | undefined;
      await Promise.race([
        dependencies.endSession().catch(() => {}),
        new Promise((resolve) => (timer = setTimeout(resolve, LOGOUT_WAIT_MS))),
      ]);
      clearTimeout(timer);
      await forget();
      show({ status: "signedOut" });
    },

    async expire() {
      if (state.status !== "signedIn") return;
      show({ status: "signedOut", notice: "expired" });
      await forget();
    },
  };
}
