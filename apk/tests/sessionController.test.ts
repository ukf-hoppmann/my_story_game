import { BACK, createDoubles } from "./doubles";

beforeEach(() => localStorage.clear());

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

async function signedIn() {
  const doubles = createDoubles({ stored: "old-token" });
  await doubles.controller.start();
  return doubles;
}

async function signingIn() {
  const doubles = createDoubles();
  await doubles.controller.start();
  await doubles.controller.signIn();
  return doubles;
}

describe("at the start", () => {
  test("a stored session signs in", async () => {
    const { controller } = await signedIn();

    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.token()).toBe("old-token");
  });

  test("without one the user is signed out", async () => {
    const { controller } = createDoubles();
    await controller.start();

    expect(controller.state()).toEqual({ status: "signedOut" });
    expect(controller.token()).toBeNull();
  });

  test("an unreadable vault means signed out", async () => {
    const { controller, dependencies } = createDoubles();
    dependencies.vault.load.mockRejectedValue(new Error("broken"));
    await controller.start();

    expect(controller.state()).toEqual({ status: "signedOut" });
  });
});

describe("signing in", () => {
  test("opens the login page of the backend with the challenge, never the verifier", async () => {
    const { controller, dependencies } = await signingIn();

    expect(dependencies.loginWindow.open).toHaveBeenCalledWith(
      "https://backend.example.com/api/v1/auth/login?app_challenge=challenge-of-the-verifier",
    );
    expect(controller.state()).toEqual({ status: "signingIn" });
  });

  test("the way back exchanges the code, stores the session and closes the window", async () => {
    const { controller, dependencies, openUrl, stored } = await signingIn();

    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(dependencies.redeem).toHaveBeenCalledWith("one-time", "the-verifier");
    expect(stored()).toBe("new-token");
    expect(controller.state()).toEqual({ status: "signedIn" });
    expect(controller.token()).toBe("new-token");
    expect(dependencies.loginWindow.close).toHaveBeenCalled();
    expect(localStorage.getItem("storygame.pendingLogin")).toBe("");
    expect(JSON.stringify(localStorage)).not.toContain("new-token");
  });

  test("works after Android ended the app in between", async () => {
    (await signingIn()).controller.state();
    const restarted = createDoubles({ launchUrl: `${BACK}?code=one-time` });

    await restarted.controller.start();

    expect(restarted.controller.state()).toEqual({ status: "signedIn" });
    expect(restarted.dependencies.redeem).toHaveBeenCalledWith("one-time", "the-verifier");
  });

  test("the same way back delivered twice is exchanged once", async () => {
    const { dependencies, openUrl } = await signingIn();

    openUrl(`${BACK}?code=one-time`);
    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(dependencies.redeem).toHaveBeenCalledTimes(1);
  });

  test("a way back without a running login is ignored", async () => {
    const { controller, dependencies, openUrl } = createDoubles();
    await controller.start();

    openUrl(`${BACK}?code=one-time`);
    openUrl(`${BACK}?error=1`);
    await flush();

    expect(dependencies.redeem).not.toHaveBeenCalled();
    expect(controller.state()).toEqual({ status: "signedOut" });
  });

  test("closing the window leads back to the start page", async () => {
    const { controller, closeWindow } = await signingIn();

    closeWindow();

    expect(controller.state()).toEqual({ status: "signedOut" });
  });

  test("a way back that arrives after the window reported closed still counts", async () => {
    const { controller, openUrl, closeWindow } = await signingIn();

    closeWindow();
    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(controller.state()).toEqual({ status: "signedIn" });
  });

  test.each([
    ["the provider's error", `${BACK}?error=1`],
    ["a refused code", `${BACK}?code=used`],
  ])("%s leads to a notice", async (_name, url) => {
    const { controller, dependencies, openUrl, stored } = await signingIn();
    dependencies.redeem.mockRejectedValue(new Error("refused"));

    openUrl(url);
    await flush();

    expect(controller.state()).toEqual({ status: "signedOut", notice: "loginFailed" });
    expect(stored()).toBeNull();
  });

  test("a session that cannot be stored counts as failed", async () => {
    const { controller, dependencies, openUrl } = await signingIn();
    dependencies.vault.save.mockRejectedValue(new Error("full"));

    openUrl(`${BACK}?code=one-time`);
    await flush();

    expect(controller.state()).toEqual({ status: "signedOut", notice: "loginFailed" });
    expect(controller.token()).toBeNull();
  });

  test("a browser that cannot open leads to a notice", async () => {
    const { controller, dependencies } = createDoubles();
    await controller.start();
    dependencies.loginWindow.open.mockRejectedValue(new Error("no browser"));

    await controller.signIn();

    expect(controller.state()).toEqual({ status: "signedOut", notice: "loginFailed" });
  });
});

describe("signing out", () => {
  test("ends the session at the backend, then removes token and data", async () => {
    const { controller, dependencies, stored } = await signedIn();
    dependencies.endSession.mockImplementation(async () => {
      expect(controller.token()).toBe("old-token");
      return { logout_url: "unused" };
    });

    await controller.signOut();

    expect(dependencies.endSession).toHaveBeenCalled();
    expect(stored()).toBeNull();
    expect(controller.token()).toBeNull();
    expect(dependencies.clearData).toHaveBeenCalled();
    expect(controller.state()).toEqual({ status: "signedOut" });
    // The provider's page is not opened.
    expect(dependencies.loginWindow.open).not.toHaveBeenCalled();
  });

  test("removes the token also when the backend does not answer", async () => {
    const { controller, dependencies, stored } = await signedIn();
    dependencies.endSession.mockRejectedValue(new TypeError("no network"));

    await controller.signOut();

    expect(stored()).toBeNull();
    expect(controller.state()).toEqual({ status: "signedOut" });
  });

  test("does not wait for ever", async () => {
    vi.useFakeTimers();
    try {
      const { controller, dependencies, stored } = await signedIn();
      dependencies.endSession.mockReturnValue(new Promise(() => {}));

      const done = controller.signOut();
      await vi.advanceTimersByTimeAsync(10_000);
      await done;

      expect(stored()).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("a session the backend refuses", () => {
  test("is removed and asks to sign in again", async () => {
    const { controller, dependencies, stored } = await signedIn();

    await controller.expire();

    expect(stored()).toBeNull();
    expect(dependencies.clearData).toHaveBeenCalled();
    expect(controller.state()).toEqual({ status: "signedOut", notice: "expired" });
  });

  test("changes nothing when nobody is signed in", async () => {
    const { controller } = createDoubles();
    await controller.start();

    await controller.expire();

    expect(controller.state()).toEqual({ status: "signedOut" });
  });
});

test("listeners hear every change until they leave", async () => {
  const { controller } = createDoubles({ stored: "old-token" });
  const listener = vi.fn();
  const leave = controller.subscribe(listener);
  await controller.start();
  expect(listener).toHaveBeenCalled();

  listener.mockClear();
  leave();
  await controller.signOut();

  expect(listener).not.toHaveBeenCalled();
});
