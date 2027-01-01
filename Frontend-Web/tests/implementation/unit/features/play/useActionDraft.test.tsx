import { act, render, renderHook, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useActionDraft } from "../../../../../src/features/play/useActionDraft";

function start() {
  return renderHook(() => useActionDraft(null));
}

describe("useActionDraft", () => {
  it("keeps the picked option only while the text matches it", () => {
    const { result } = start();
    act(() => result.current.pick("Rasten"));
    expect(result.current.input).toBe("Rasten");
    expect(result.current.activeOption).toBe("Rasten");

    act(() => result.current.type("Rasten"));
    expect(result.current.activeOption).toBe("Rasten");
    act(() => result.current.type("Rasten!"));
    expect(result.current.activeOption).toBeNull();
  });

  it("replaces text and option together, or the text alone", () => {
    const { result } = start();
    act(() => result.current.pick("Rasten"));
    act(() => result.current.setInput(""));
    expect(result.current.activeOption).toBe("Rasten");
    act(() => result.current.replace("Neu"));
    expect(result.current.input).toBe("Neu");
    expect(result.current.activeOption).toBeNull();
  });

  it("grows the field with its text and with new content", () => {
    function Field({ content }: { content: unknown }) {
      const { inputRef } = useActionDraft(content);
      return <textarea ref={inputRef} aria-label="Feld" />;
    }
    const height = vi.spyOn(HTMLTextAreaElement.prototype, "scrollHeight", "get").mockReturnValue(80);
    const { rerender } = render(<Field content={1} />);
    expect(screen.getByLabelText("Feld").style.height).toBe("80px");

    height.mockReturnValue(120);
    rerender(<Field content={2} />);
    expect(screen.getByLabelText("Feld").style.height).toBe("120px");
    height.mockRestore();
  });
});
