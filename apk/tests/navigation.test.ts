import { createBackStack } from "../src/ui/back";
import { parentPath, paths } from "../src/ui/paths";

test.each([
  ["/", null],
  ["/new", "/"],
  ["/new/proposal", "/new"],
  [paths.game("r1"), "/"],
  [paths.game("r1", "world"), "/"],
  ["/stories/r1/world/e2", "/stories/r1/world"],
])("back from %s leads to %s", (from, to) => {
  expect(parentPath(from)).toBe(to);
});

test("the newest open thing closes first, then the app goes back, then it is left", () => {
  const stack = createBackStack();
  const calls: string[] = [];
  let canGoBack = true;
  stack.setFallback(() => (canGoBack ? (calls.push("back"), true) : false));
  const closeSheet = stack.register(() => calls.push("sheet"));
  const closeDialog = stack.register(() => calls.push("dialog"));

  expect(stack.press()).toBe(true);
  closeDialog();
  expect(stack.press()).toBe(true);
  closeSheet();
  expect(stack.press()).toBe(true);
  canGoBack = false;
  expect(stack.press()).toBe(false);

  expect(calls).toEqual(["dialog", "sheet", "back"]);
});
