import "@testing-library/jest-dom/vitest";
import "../src/i18n";

// Tests describe the phone unless they say otherwise; jsdom opens a wide window.
if (typeof window !== "undefined") {
  for (const [key, value] of Object.entries({ innerWidth: 390, innerHeight: 844 })) {
    Object.defineProperty(window, key, { configurable: true, writable: true, value });
  }
}
