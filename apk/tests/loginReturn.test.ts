import { parseLoginReturn } from "../src/app/loginReturn";

const BACK = "io.github.ukf-hoppmann.storygame://login";

test("reads the one-time code", () => {
  expect(parseLoginReturn(`${BACK}?code=a-b_c`)).toEqual({ kind: "code", code: "a-b_c" });
});

test("reads a failed login", () => {
  expect(parseLoginReturn(`${BACK}?error=1`)).toEqual({ kind: "error" });
});

test.each([
  BACK,
  `${BACK}?code=`,
  `${BACK}evil?code=x`,
  "io.github.ukf-hoppmann.storygame://other?code=x",
  "https://example.com/login?code=x",
  "",
])("ignores %s", (url) => {
  expect(parseLoginReturn(url)).toBeNull();
});
