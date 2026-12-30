import { afterEach, describe, expect, it, vi } from "vitest";
import { leaveAfterLogout, login } from "../../../../src/api/auth";
import { API_BASE_URL } from "../../../../src/api/client";

function openedFrom(path: string): string {
  window.history.replaceState(null, "", path);
  const open = vi.fn();
  login(open);
  return open.mock.calls[0][0] as string;
}

describe("auth", () => {
  afterEach(() => {
    window.history.replaceState(null, "", "/");
  });

  it("opens the backend's login and names the current page as the way back", () => {
    expect(openedFrom("/stories/1?tab=2&x=3")).toBe(
      `${API_BASE_URL}/api/v1/auth/login?return_to=%2Fstories%2F1%3Ftab%3D2%26x%3D3`,
    );
  });

  it("does not take the note of a failed login along", () => {
    expect(openedFrom("/?login_error=1")).toBe(`${API_BASE_URL}/api/v1/auth/login?return_to=%2F`);
  });

  it("leaves for the address the backend named after the logout", () => {
    const open = vi.fn();

    leaveAfterLogout("http://provider.test/logout", open);

    expect(open).toHaveBeenCalledWith("http://provider.test/logout");
  });
});
