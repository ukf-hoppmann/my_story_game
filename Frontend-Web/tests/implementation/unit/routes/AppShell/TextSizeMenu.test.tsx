import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it } from "vitest";
import appReducer from "../../../../../src/app/appSlice";
import { TEXT_SIZE_KEY } from "../../../../../src/utils/textSize";
import { TextSizeMenu } from "../../../../../src/routes/AppShell/TextSizeMenu";

function renderMenu() {
  const store = configureStore({ reducer: { app: appReducer } });
  return render(
    <Provider store={store}>
      <TextSizeMenu />
    </Provider>,
  );
}

describe("TextSizeMenu", () => {
  afterEach(() => {
    localStorage.clear();
    document.documentElement.style.fontSize = "";
  });

  it("applies the chosen size to the page and remembers it", async () => {
    const user = userEvent.setup();
    renderMenu();

    await user.click(screen.getByRole("button", { name: "Schriftgröße" }));
    expect(screen.getByRole("button", { name: "Normal" })).toHaveAttribute("aria-pressed", "true");
    await user.click(screen.getByRole("button", { name: "Sehr groß" }));

    expect(document.documentElement.style.fontSize).toBe("130%");
    expect(localStorage.getItem(TEXT_SIZE_KEY)).toBe("xlarge");
    expect(screen.getByRole("button", { name: "Sehr groß" })).toHaveAttribute("aria-pressed", "true");
  });

  it("leaves the browser's own size alone at normal and closes on Escape", async () => {
    const user = userEvent.setup();
    renderMenu();

    expect(document.documentElement.style.fontSize).toBe("");
    await user.click(screen.getByRole("button", { name: "Schriftgröße" }));
    await user.keyboard("{Escape}");

    expect(screen.queryByRole("button", { name: "Normal" })).not.toBeInTheDocument();
  });
});
