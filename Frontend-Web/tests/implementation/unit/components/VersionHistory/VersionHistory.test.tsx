import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { formatDateTime } from "../../../../../src/utils/formatDateTime";
import { VersionHistory, type HistoryVersion } from "../../../../../src/components/VersionHistory/VersionHistory";

type Version = HistoryVersion & { text: string };

function version(overrides: Partial<Version>): Version {
  return {
    version_id: "1",
    created_at: "2026-10-05T10:00:00Z",
    created_by: "admin-1",
    is_active: true,
    text: "Neu",
    ...overrides,
  };
}

function renderHistory(props: { versions?: Version[]; isLoading?: boolean; error?: unknown }) {
  render(
    <VersionHistory
      versions={props.versions}
      isLoading={props.isLoading ?? false}
      error={props.error}
      renderText={(item) => item.text}
    />,
  );
}

const cellsOf = (item: HTMLElement) => [...item.querySelectorAll("div > span")].map((cell) => cell.textContent);

describe("VersionHistory", () => {
  it("shows only a loading hint while there are no versions yet", () => {
    renderHistory({ isLoading: true });

    expect(screen.getByText("Lade den Verlauf …")).toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("shows the error, with its own fallback when there is no message", () => {
    renderHistory({ error: { code: "boom", message: "" } });

    expect(screen.getByText("Der Verlauf konnte nicht geladen werden.")).toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("shows date, editor, the active mark and the given line per version, in order", () => {
    renderHistory({
      versions: [
        version({}),
        version({ version_id: "2", created_at: "2026-10-01T08:00:00Z", created_by: null, is_active: false, text: "Alt" }),
      ],
    });

    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(cellsOf(items[0])).toEqual([formatDateTime("2026-10-05T10:00:00Z"), "admin-1", "aktuell"]);
    expect(cellsOf(items[1])).toEqual([formatDateTime("2026-10-01T08:00:00Z"), "System"]);
    expect(within(items[0]).getByText("Neu")).toBeInTheDocument();
    expect(within(items[1]).getByText("Alt")).toBeInTheDocument();
  });

  it("shows the source only for a version that has one", () => {
    renderHistory({ versions: [version({ source: "toml_reset" }), version({ version_id: "2" })] });

    const items = screen.getAllByRole("listitem");
    expect(cellsOf(items[0])[0]).toBe("Auf Original zurückgesetzt");
    expect(cellsOf(items[1])[0]).toBe(formatDateTime("2026-10-05T10:00:00Z"));
  });
});
