import { configureStore } from "@reduxjs/toolkit";
import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { Provider } from "react-redux";
import { describe, expect, it } from "vitest";
import type { PromptProfileCatalog } from "../../../../../src/api/types";
import wizardReducer, { fieldChanged, wizardReset } from "../../../../../src/features/wizard/wizardSlice";
import { useCatalogDefaults } from "../../../../../src/features/wizard/useCatalogDefaults";

function catalog(genre: string): PromptProfileCatalog {
  return {
    package_id: "story.base",
    package_version: "1",
    categories: [
      { id: "genre", default_option_id: genre, options: [] },
      { id: "tone", default_option_id: "balanced", options: [] },
      { id: "pacing", default_option_id: "slow", options: [] },
    ],
  };
}

function start() {
  const store = configureStore({ reducer: { wizard: wizardReducer } });
  const wrapper = ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>;
  const hook = renderHook(({ value }) => useCatalogDefaults(value), {
    wrapper,
    initialProps: { value: undefined as PromptProfileCatalog | undefined },
  });
  return { store, ...hook };
}

describe("useCatalogDefaults", () => {
  it("seeds the untouched fields, but neither the tone nor a chosen one", () => {
    const { store, rerender } = start();
    act(() => void store.dispatch(fieldChanged({ field: "pacing", value: "fast" })));

    rerender({ value: catalog("fantasy") });

    expect(store.getState().wizard.genre).toBe("fantasy");
    expect(store.getState().wizard.pacing).toBe("fast");
    expect(store.getState().wizard.tone).toBe("");
  });

  it("runs again only when the catalog changes", () => {
    const { store, rerender } = start();
    const first = catalog("fantasy");
    rerender({ value: first });
    act(() => void store.dispatch(fieldChanged({ field: "genre", value: "" })));

    rerender({ value: first });
    expect(store.getState().wizard.genre).toBe("");

    rerender({ value: catalog("mystery") });
    expect(store.getState().wizard.genre).toBe("mystery");
  });

  it("seeds again when the dialog opens anew after a reset, with the same catalog", () => {
    const value = catalog("fantasy");
    const { store, rerender, unmount } = start();
    rerender({ value });
    act(() => void store.dispatch(wizardReset()));
    unmount();

    renderHook(() => useCatalogDefaults(value), {
      wrapper: ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>,
    });

    expect(store.getState().wizard.genre).toBe("fantasy");
  });
});
