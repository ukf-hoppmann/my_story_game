// A picture in the story that could not be loaded is loaded once the network is back.
import { act, render, screen } from "@testing-library/react";
import type { SceneImage } from "@web/api/types";
import { SceneImageMessage } from "../src/screens/Play/SceneImageMessage";

let online = true;

function network(next: boolean) {
  online = next;
  act(() => void window.dispatchEvent(new Event(next ? "online" : "offline")));
}

beforeEach(() => {
  online = true;
  vi.spyOn(navigator, "onLine", "get").mockImplementation(() => online);
  URL.createObjectURL = () => "blob:picture";
  URL.revokeObjectURL = () => {};
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const image = { image_id: "p1", turn_sequence: 2, status: "ready" } as SceneImage;

it("loads the picture again when the network is back, and keeps a loaded one without it", async () => {
  const fetched = vi.fn(async (): Promise<Response> => {
    if (!online) throw new TypeError("Failed to fetch");
    return new Response("png");
  });
  vi.stubGlobal("fetch", fetched);
  online = false;
  render(<SceneImageMessage runId="r1" image={image} onOpen={() => {}} />);
  expect(screen.queryByRole("img")).not.toBeInTheDocument();

  network(true);
  expect(await screen.findByRole("img")).toHaveAttribute("src", "blob:picture");

  const requests = fetched.mock.calls.length;
  network(false);
  network(true);
  expect(screen.getByRole("img")).toBeInTheDocument();
  expect(fetched).toHaveBeenCalledTimes(requests);
});
