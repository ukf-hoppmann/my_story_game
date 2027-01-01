// @vitest-environment node
import { checkBackendUrl } from "../buildSettings";

test.each(["https://backend.example.com", "https://example.com/story"])("accepts %s", (url) => {
  expect(() => checkBackendUrl(url)).not.toThrow();
});

test.each([undefined, "", "backend.example.com", "http://backend.example.com", "https://backend.example.com/", "https://x.example.com?a=1"])(
  "stops the build for %s with a clear message",
  (url) => {
    expect(() => checkBackendUrl(url)).toThrow(/VITE_API_BASE_URL/);
  },
);
