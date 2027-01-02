import "@testing-library/jest-dom/vitest";
import "../src/i18n";

// Tests describe the phone unless they say otherwise; jsdom opens a wide window.
if (typeof window !== "undefined") {
  for (const [key, value] of Object.entries({ innerWidth: 390, innerHeight: 844 })) {
    Object.defineProperty(window, key, { configurable: true, writable: true, value });
  }
}

// Redux batches its notifications with an animation frame and a fallback timer.
// That timer can fire after a test file's DOM is gone, where it calls
// cancelAnimationFrame and fails the run; without the former it uses a plain timer.
if (typeof window !== "undefined") Object.defineProperty(window, "requestAnimationFrame", { value: undefined, writable: true });
