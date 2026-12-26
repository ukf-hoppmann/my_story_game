import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useAutoSizeTextarea } from "../../../../src/components/useAutoSizeTextarea";

function Field({
  value,
  content,
  extraHeight,
  shown = true,
}: {
  value: string;
  content?: unknown;
  extraHeight?: number;
  shown?: boolean;
}) {
  const ref = useAutoSizeTextarea(value, { content, extraHeight });
  return shown ? <textarea ref={ref} aria-label="Feld" value={value} readOnly /> : null;
}

const field = () => screen.getByLabelText<HTMLTextAreaElement>("Feld");

describe("useAutoSizeTextarea", () => {
  beforeEach(() => {
    vi.spyOn(HTMLTextAreaElement.prototype, "scrollHeight", "get").mockImplementation(function (
      this: HTMLTextAreaElement,
    ) {
      return this.value.split("\n").length * 20;
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fits the field to its text, plus the extra height", () => {
    const { rerender } = render(<Field value="a" extraHeight={2} />);
    expect(field().style.height).toBe("22px");

    rerender(<Field value={"a\nb"} extraHeight={2} />);
    expect(field().style.height).toBe("42px");
  });

  it("fits a field that appears again with unchanged text", () => {
    const { rerender } = render(<Field value={"a\nb"} />);
    rerender(<Field value={"a\nb"} shown={false} />);
    rerender(<Field value={"a\nb"} />);

    expect(field().style.height).toBe("40px");
  });

  it("leaves a dragged height until the text or the content change", () => {
    const { rerender } = render(<Field value="a" content={1} />);
    field().style.height = "200px";

    rerender(<Field value="a" content={1} />);
    expect(field().style.height).toBe("200px");

    rerender(<Field value="a" content={2} />);
    expect(field().style.height).toBe("20px");
  });
});
