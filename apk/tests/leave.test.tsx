// Holding back a change of page while something is unsaved.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act, useState } from "react";
import { BackContext, createBackStack, useGoBack } from "../src/ui/back";
import { LeaveContext, createLeaveStack, useLeave, useLeaveGuard } from "../src/ui/leave";

function Page({ discarded }: { discarded: () => void }) {
  const [dirty, setDirty] = useState(false);
  const question = useLeaveGuard(dirty, () => {
    discarded();
    setDirty(false);
  });
  return (
    <>
      <button onClick={() => setDirty(true)}>edit</button>
      {question.asking && (
        <>
          <button onClick={question.stay}>stay</button>
          <button onClick={question.leave}>drop</button>
        </>
      )}
    </>
  );
}

function Bar({ go }: { go: () => void }) {
  const leave = useLeave();
  const goBack = useGoBack();
  return (
    <>
      <button onClick={() => leave(go)}>other page</button>
      <button onClick={goBack}>back</button>
    </>
  );
}

function open() {
  const stack = createBackStack();
  const calls = { go: vi.fn(), back: vi.fn(() => true), discarded: vi.fn() };
  stack.setFallback(calls.back);
  render(
    <BackContext.Provider value={stack}>
      <LeaveContext.Provider value={createLeaveStack()}>
        <Page discarded={calls.discarded} />
        <Bar go={calls.go} />
      </LeaveContext.Provider>
    </BackContext.Provider>,
  );
  return { ...calls, pressBack: () => act(() => void stack.press()) };
}

const click = (name: string) => userEvent.click(screen.getByRole("button", { name }));

test("with nothing unsaved the change happens at once", async () => {
  const { go, back, pressBack } = open();

  await click("other page");
  pressBack();

  expect(go).toHaveBeenCalledTimes(1);
  expect(back).toHaveBeenCalledTimes(1);
});

test("another page waits for the answer", async () => {
  const { go, discarded } = open();
  await click("edit");

  await click("other page");
  expect(go).not.toHaveBeenCalled();
  await click("stay");
  expect(screen.queryByRole("button", { name: "drop" })).toBeNull();
  expect(go).not.toHaveBeenCalled();

  await click("other page");
  await click("drop");

  expect(discarded).toHaveBeenCalledTimes(1);
  expect(go).toHaveBeenCalledTimes(1);
});

test("going back asks too and goes back after the answer", async () => {
  const { back, discarded } = open();
  await click("edit");

  await click("back");
  expect(back).not.toHaveBeenCalled();
  await click("drop");

  expect(discarded).toHaveBeenCalledTimes(1);
  expect(back).toHaveBeenCalledTimes(1);
});
