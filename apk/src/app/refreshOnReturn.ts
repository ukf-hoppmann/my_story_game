// What was loaded is asked again when the app comes back to the front, and
// after unlocking: a query that failed behind the lock stays failed otherwise.
import { apiSlice } from "@web/api/apiSlice";
import type { AppState } from "../native/appState";
import type { SessionController } from "./sessionController";
import type { AppStore } from "./store";

function askAgain(store: AppStore): void {
  for (const query of Object.values(store.getState()[apiSlice.reducerPath].queries)) {
    if (!query?.endpointName) continue;
    const endpoint = apiSlice.endpoints[query.endpointName as keyof typeof apiSlice.endpoints] as unknown as {
      initiate: (args: unknown, options: object) => Parameters<AppStore["dispatch"]>[0];
    };
    store.dispatch(endpoint.initiate(query.originalArgs, { forceRefetch: true, subscribe: false }));
  }
}

export function refreshOnReturn(controller: SessionController, store: AppStore, appState: AppState): void {
  let before = controller.state().status;
  controller.subscribe(() => {
    const now = controller.state().status;
    const unlocked = before === "locked" && now === "signedIn";
    before = now;
    if (unlocked) askAgain(store);
  });
  appState.onChange((active) => {
    // Later: the controller decides first whether the app locks now.
    if (active) queueMicrotask(() => controller.state().status === "signedIn" && askAgain(store));
  });
}
