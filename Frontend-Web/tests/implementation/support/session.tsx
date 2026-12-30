import { configureStore } from "@reduxjs/toolkit";
import { setupListeners } from "@reduxjs/toolkit/query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { onTestFinished } from "vitest";
import { apiSlice } from "../../../src/api/apiSlice";
import { sessionWatcher } from "../../../src/api/sessionWatcher";
import type { SessionInfo } from "../../../src/api/types";

export const ANONYMOUS: SessionInfo = { authenticated: false, username: null, is_admin: false };
export const SIGNED_IN: SessionInfo = {
  authenticated: true,
  username: "TestPlayer",
  is_admin: false,
};
export const ADMIN: SessionInfo = { authenticated: true, username: "TestAdmin", is_admin: true };

/** Renders a layout route around one page next to a public start page, with the store wired like the app's. */
export function renderGuarded(gate: ReactElement, content: string) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(apiSlice.middleware, sessionWatcher),
  });
  // RTK Query registers these only once until they are removed again.
  onTestFinished(setupListeners(store.dispatch));
  const router = createMemoryRouter(
    [
      { path: "/", element: <div>Startseite</div> },
      { element: gate, children: [{ path: "/guarded", element: <div>{content}</div> }] },
    ],
    { initialEntries: ["/guarded"] },
  );
  render(
    <Provider store={store}>
      <RouterProvider router={router} />
    </Provider>,
  );
  return store;
}
