import { waitingView } from "../src/app/waiting";

test.each([
  [false, 0, "offline"],
  [false, 500_000, "offline"],
  [true, 0, "checking"],
  [true, 2_999, "checking"],
  [true, 3_000, "starting"],
  [true, 74_999, "starting"],
  [true, 75_000, "unreachable"],
])("network %s after %i ms shows %s", (online, waited, view) => {
  expect(waitingView(online, waited)).toBe(view);
});
