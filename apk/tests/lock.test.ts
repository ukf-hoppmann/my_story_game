// The lock of a session that the device guards with its screen lock.
import { LOCK_AFTER_MS } from "../src/app/sessionController";
import { BACK, createDoubles } from "./doubles";

beforeEach(() => localStorage.clear());

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

const LONG = LOCK_AFTER_MS + 1;

async function guarded(options: Parameters<typeof createDoubles>[0] = {}) {
  const doubles = createDoubles({ stored: "old-token", protect: true, ...options });
  await doubles.controller.start();
  await flush();
  return doubles;
}

test("15 minutes", () => {
  expect(LOCK_AFTER_MS).toBe(15 * 60_000);
});

describe("at the start", () => {
  test("a guarded session asks at once and signs in after it", async () => {
    const { controller, dependencies } = await guarded();

    expect(dependencies.vault.load).toHaveBeenCalledTimes(1);
    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.token()).toBe("old-token");
  });

  test("shows the lock while the system asks", async () => {
    const doubles = createDoubles({ stored: "old-token", protect: true });
    doubles.dependencies.vault.load.mockReturnValue(new Promise(() => {}));

    void doubles.controller.start();
    await flush();

    expect(doubles.controller.state()).toEqual({ status: "locked" });
    expect(doubles.controller.token()).toBeNull();
    expect(doubles.controller.view()).toBeNull();
  });

  test.each([
    ["cancelled", async () => ({ status: "cancelled" as const })],
    ["failed", async () => Promise.reject(new Error("no prompt"))],
  ])("stays locked when the question is %s, and asks again on request", async (_name, answer) => {
    const doubles = createDoubles({ stored: "old-token", protect: true });
    doubles.dependencies.vault.load.mockImplementationOnce(answer);
    await doubles.controller.start();

    expect(doubles.controller.state()).toEqual({ status: "locked" });
    expect(doubles.stored()).toBe("old-token");

    await doubles.controller.unlock();

    expect(doubles.controller.state()).toEqual({ status: "signedIn" });
  });

  test("a key that no longer works removes the session and asks to sign in", async () => {
    const doubles = createDoubles({ stored: "old-token", protect: true });
    doubles.dependencies.vault.load.mockResolvedValue({ status: "unreadable" });

    await doubles.controller.start();

    expect(doubles.controller.state()).toEqual({ status: "signedOut", notice: "expired" });
    expect(doubles.stored()).toBeNull();
    expect(doubles.dependencies.clearData).toHaveBeenCalled();
  });

  test("an unguarded session that cannot be read asks to sign in", async () => {
    const doubles = createDoubles({ stored: "old-token" });
    doubles.dependencies.vault.load.mockResolvedValue({ status: "unreadable" });

    await doubles.controller.start();

    expect(doubles.controller.state()).toEqual({ status: "signedOut", notice: "expired" });
    expect(doubles.stored()).toBeNull();
  });

  test("the way back of a login after Android ended the app needs no unlock", async () => {
    const doubles = createDoubles({ stored: "old-token", protect: true, launchUrl: `${BACK}?code=one-time` });
    doubles.dependencies.pending.start("the-verifier");

    await doubles.controller.start();

    expect(doubles.controller.state()).toEqual({ status: "signedIn" });
    expect(doubles.controller.token()).toBe("new-token");
    expect(doubles.dependencies.vault.load).not.toHaveBeenCalled();
  });

  test("a failed way back leaves the lock and the old session", async () => {
    const doubles = createDoubles({ stored: "old-token", protect: true, launchUrl: `${BACK}?error=1` });
    doubles.dependencies.pending.start("the-verifier");

    await doubles.controller.start();

    expect(doubles.controller.state()).toEqual({ status: "locked", notice: "loginFailed" });
    expect(doubles.stored()).toBe("old-token");
  });
});

describe("in the background", () => {
  test("more than 15 minutes lock, forget the token and ask at once", async () => {
    const { controller, dependencies, away } = await guarded();
    const view = controller.view();
    dependencies.vault.load.mockReturnValue(new Promise(() => {}));

    away(LONG);

    expect(controller.state()).toEqual({ status: "locked" });
    expect(controller.token()).toBeNull();
    // The screens stay, hidden behind the lock.
    expect(controller.view()).toBe(view);
    expect(dependencies.vault.load).toHaveBeenCalledTimes(2);
    expect(dependencies.clearData).not.toHaveBeenCalled();
  });

  test("unlocking brings the same screens back", async () => {
    const { controller, away } = await guarded();
    const view = controller.view();

    away(LONG);
    await flush();

    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.view()).toBe(view);
  });

  test("15 minutes do not lock", async () => {
    const { controller, away } = await guarded();

    away(LOCK_AFTER_MS);

    expect(controller.state()).toEqual({ status: "signedIn" });
  });

  test("an unguarded session never locks", async () => {
    const doubles = createDoubles({ stored: "old-token" });
    await doubles.controller.start();

    doubles.away(LONG);

    expect(doubles.controller.state()).toEqual({ status: "signedIn" });
  });

  test("a session stored by a login is guarded from then on", async () => {
    const doubles = createDoubles({ protect: true });
    await doubles.controller.start();
    await doubles.controller.signIn();
    doubles.openUrl(`${BACK}?code=one-time`);
    await flush();
    doubles.dependencies.vault.load.mockReturnValue(new Promise(() => {}));

    doubles.away(LONG);

    expect(doubles.controller.state()).toEqual({ status: "locked" });
  });

  test("the time in the login window does not count", async () => {
    const { controller, away } = createDoubles({ protect: true });
    await controller.start();
    await controller.signIn();

    away(LONG);

    expect(controller.state()).toEqual({ status: "signingIn" });
  });

  test("a refused request that was running does not remove the session", async () => {
    const { controller, dependencies, away, stored } = await guarded();
    dependencies.vault.load.mockReturnValue(new Promise(() => {}));
    away(LONG);

    await controller.expire();

    expect(controller.state()).toEqual({ status: "locked" });
    expect(stored()).toBe("old-token");
    expect(dependencies.clearData).not.toHaveBeenCalled();
  });
});

describe("requests while locked", () => {
  test("none is sent without its token", async () => {
    const { controller, dependencies, away } = await guarded();
    expect(controller.requestToken()).toBe("old-token");
    dependencies.vault.load.mockReturnValue(new Promise(() => {}));

    away(LONG);

    expect(() => controller.requestToken()).toThrow();
  });

  test("except the exchange of a new login", async () => {
    const { controller, dependencies, away, openUrl } = await guarded();
    dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
    away(LONG);
    await flush();
    dependencies.redeem.mockImplementation(async () => {
      throw new Error("never reached");
    });
    let sent: string | null | undefined;
    dependencies.redeem.mockImplementation((_code: string, _verifier: string) => {
      sent = controller.requestToken();
      return Promise.resolve({ session_token: "new-token" });
    });

    await controller.signIn();
    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(sent).toBeNull();
    expect(controller.state()).toEqual({ status: "signedIn" });
  });
});

describe("signing in with the password instead", () => {
  async function cancelled() {
    const doubles = await guarded();
    doubles.dependencies.vault.load.mockResolvedValue({ status: "cancelled" });
    doubles.away(LONG);
    await flush();
    await doubles.controller.signIn();
    return doubles;
  }

  test("opens the login and stays locked", async () => {
    const { controller, dependencies, closeWindow } = await cancelled();

    expect(dependencies.loginWindow.open).toHaveBeenCalled();
    expect(controller.state()).toEqual({ status: "locked" });

    closeWindow();

    expect(controller.state()).toEqual({ status: "locked" });
  });

  test("replaces the session and the screens only once the new one stands", async () => {
    const { controller, dependencies, openUrl, stored } = await cancelled();
    const view = controller.view();

    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(stored()).toBe("new-token");
    expect(controller.token()).toBe("new-token");
    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.view()).not.toBe(view);
    expect(dependencies.clearData).toHaveBeenCalled();
  });

  test("keeps the old session and screens when it fails", async () => {
    const { controller, dependencies, openUrl, stored } = await cancelled();
    const view = controller.view();
    dependencies.redeem.mockRejectedValue(new Error("refused"));

    openUrl(`${BACK}?code=used`);
    await flush();

    expect(controller.state()).toEqual({ status: "locked", notice: "loginFailed" });
    expect(stored()).toBe("old-token");
    expect(controller.view()).toBe(view);
    expect(dependencies.clearData).not.toHaveBeenCalled();
  });

  test("a browser that cannot open says so on the lock screen", async () => {
    const { controller, dependencies } = await cancelled();
    dependencies.loginWindow.open.mockRejectedValue(new Error("no browser"));

    await controller.signIn();

    expect(controller.state()).toEqual({ status: "locked", notice: "loginFailed" });
  });

  test("an unlock answering late does not undo the new session", async () => {
    const { controller, dependencies, openUrl } = await cancelled();
    let answer: (value: { status: "unreadable" }) => void = () => {};
    dependencies.vault.load.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    const asking = controller.unlock();
    openUrl(`${BACK}?code=one-time`);
    await flush();

    answer({ status: "unreadable" });
    await asking;

    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.token()).toBe("new-token");
  });
});
