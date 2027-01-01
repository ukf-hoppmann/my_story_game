import { createPendingLogin } from "../src/app/pendingLogin";

let time = 1_000_000;
const pending = createPendingLogin(() => time);

beforeEach(() => {
  localStorage.clear();
  time = 1_000_000;
});

test("keeps the verifier for the return, also in a newly started app", () => {
  pending.start("secret");

  expect(createPendingLogin(() => time).verifier()).toBe("secret");
});

test("forgets it after ten minutes", () => {
  pending.start("secret");

  time += 10 * 60_000;
  expect(pending.verifier()).toBe("secret");
  time += 1;
  expect(pending.verifier()).toBeNull();
});

test("is empty after clearing and with damaged text", () => {
  pending.start("secret");
  pending.clear();
  expect(pending.verifier()).toBeNull();

  localStorage.setItem("storygame.pendingLogin", "{nonsense");
  expect(pending.verifier()).toBeNull();
  localStorage.setItem("storygame.pendingLogin", JSON.stringify({ verifier: 5, startedAt: time }));
  expect(pending.verifier()).toBeNull();
});
