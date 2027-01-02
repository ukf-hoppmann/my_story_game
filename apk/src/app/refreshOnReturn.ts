// What was loaded is asked again when the app comes back to the front, and
// after unlocking: a query that failed behind the lock stays failed otherwise.
import { apiSlice } from "@web/api/apiSlice";
import type { AppState } from "../native/appState";
import type { SessionController } from "./sessionController";
import type { AppStore } from "./store";

type Query = NonNullable<ReturnType<AppStore["getState"]>[typeof apiSlice.reducerPath]["queries"][string]>;

const queriesOf = (store: AppStore) => store.getState()[apiSlice.reducerPath].queries;

function ask(store: AppStore, query: Query): void {
  const endpoint = apiSlice.endpoints[query.endpointName as keyof typeof apiSlice.endpoints] as unknown as {
    initiate: (args: unknown, options: object) => Parameters<AppStore["dispatch"]>[0];
  };
  store.dispatch(endpoint.initiate(query.originalArgs, { forceRefetch: true, subscribe: false }));
}

/** A request that is still open cannot be asked again yet. Its failure would
 *  stay, so it is asked again once it has failed. */
function askIfItFails(controller: SessionController, store: AppStore, key: string): void {
  const stop = store.subscribe(() => {
    const query = queriesOf(store)[key];
    if (query?.status === "pending") return;
    stop();
    // Locked or signed out meanwhile: unlocking asks again, signing out forgets.
    if (query?.status === "rejected" && controller.state().status === "signedIn") ask(store, query);
  });
}

function askAgain(controller: SessionController, store: AppStore): void {
  for (const [key, query] of Object.entries(queriesOf(store))) {
    if (!query?.endpointName) continue;
    if (query.status === "pending") askIfItFails(controller, store, key);
    else ask(store, query);
  }
}

export function refreshOnReturn(controller: SessionController, store: AppStore, appState: AppState): void {
  let before = controller.state().status;
  controller.subscribe(() => {
    const now = controller.state().status;
    const unlocked = before === "locked" && now === "signedIn";
    before = now;
    if (unlocked) askAgain(controller, store);
  });
  appState.onChange((active) => {
    // Later: the controller decides first whether the app locks now.
    if (active) queueMicrotask(() => controller.state().status === "signedIn" && askAgain(controller, store));
  });
}
