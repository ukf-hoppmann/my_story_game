import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createRef, type ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../../../src/api/client";
import { ActionArea } from "../../../../../src/routes/Play/ActionArea";

function show(overrides: Partial<ComponentProps<typeof ActionArea>> = {}) {
  const props: ComponentProps<typeof ActionArea> = {
    input: "",
    inputRef: createRef<HTMLTextAreaElement>(),
    onInputChange: vi.fn(),
    turnRunning: false,
    inputEmpty: false,
    offersContinue: false,
    canSubmit: true,
    onSubmit: vi.fn(),
    submitError: undefined,
    options: [],
    optionsHidden: false,
    activeOption: null,
    onToggleOptions: vi.fn(),
    onPickOption: vi.fn(),
    replayTarget: null,
    replayError: undefined,
    isReplaying: false,
    onCancelReplay: vi.fn(),
    ...overrides,
  };
  render(<ActionArea {...props} />);
  return props;
}

const field = () => screen.getByPlaceholderText("Was tust du?");

describe("ActionArea", () => {
  it("passes typing, Enter and the button on, and Shift+Enter breaks the line", async () => {
    const props = show();
    await userEvent.type(field(), "a");
    expect(props.onInputChange).toHaveBeenCalledWith("a");
    await userEvent.type(field(), "{Shift>}{Enter}{/Shift}");
    expect(props.onSubmit).not.toHaveBeenCalled();
    await userEvent.type(field(), "{Enter}");
    await userEvent.click(screen.getByRole("button", { name: /Handlung ausführen/ }));
    expect(props.onSubmit).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole("button", { name: "Weitererzählen" })).not.toBeInTheDocument();
  });

  it("lets the story continue by a click on the one button, never by Enter", async () => {
    const props = show({ inputEmpty: true, offersContinue: true });
    await userEvent.type(field(), "{Enter}");
    expect(props.onSubmit).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: "Weitererzählen" }));
    expect(props.onSubmit).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("button", { name: /Handlung ausführen/ })).not.toBeInTheDocument();
  });

  it("locks the field while a turn runs and hides the suggestions", () => {
    show({ turnRunning: true, canSubmit: false, options: ["Rasten"] });
    expect(field()).toBeDisabled();
    expect(screen.getByRole("button", { name: /Wird ausgeführt/ })).toBeDisabled();
    expect(screen.queryByRole("button", { name: /Vorschläge/ })).not.toBeInTheDocument();
  });

  it("picks a suggestion and submits the picked one", async () => {
    const props = show({ options: ["Rasten", "Gehen"], activeOption: "Gehen" });
    await userEvent.click(screen.getByRole("button", { name: "Rasten" }));
    expect(props.onPickOption).toHaveBeenCalledWith("Rasten");
    await userEvent.click(screen.getByRole("button", { name: "Gehen" }));
    expect(props.onSubmit).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole("button", { name: "Vorschläge (2)" }));
    expect(props.onToggleOptions).toHaveBeenCalledTimes(1);
  });

  it("folds the suggestions away", () => {
    show({ options: ["Rasten"], optionsHidden: true });
    expect(screen.queryByRole("button", { name: "Rasten" })).not.toBeInTheDocument();
  });

  it("names the retelling and its refusal and can cancel it", async () => {
    const props = show({
      replayTarget: { inputId: "in-1", text: "Alt.", laterTurns: 2 },
      replayError: new ApiError(409, { error: "rewind_multiplayer", detail: "x" }),
    });
    expect(screen.getByRole("note")).toHaveTextContent("2 spätere");
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Neu erzählen" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Abbrechen" }));
    expect(props.onCancelReplay).toHaveBeenCalledTimes(1);
  });

  it("shows why a turn was refused", () => {
    show({ submitError: { status: 409, code: "turn_in_progress", message: "x" } });
    expect(screen.getByText(/Es läuft bereits ein Zug/)).toBeInTheDocument();
  });
});
