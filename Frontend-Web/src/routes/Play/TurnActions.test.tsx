import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../api/apiSlice";
import * as client from "../../api/client";
import { TurnActions } from "./TurnActions";

function show(onReplay?: () => void) {
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefault) => getDefault().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <TurnActions runId="r" turn={1} onReplay={onReplay} />
    </Provider>,
  );
}

describe("TurnActions", () => {
  afterEach(() => vi.restoreAllMocks());

  it("offers retelling the turn", async () => {
    const onReplay = vi.fn();
    show(onReplay);
    await userEvent.click(screen.getByRole("button", { name: "Ab hier neu erzählen" }));
    expect(onReplay).toHaveBeenCalledTimes(1);
  });

  it("offers nothing to retell without a handler", () => {
    show();
    expect(screen.queryByRole("button", { name: "Ab hier neu erzählen" })).not.toBeInTheDocument();
  });
});
