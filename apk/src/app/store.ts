import { configureStore, isRejected, type Middleware } from "@reduxjs/toolkit";
import { setupListeners } from "@reduxjs/toolkit/query";
import { apiSlice } from "@web/api/apiSlice";
import { SESSION_EXPIRED_CODE } from "@web/api/queryError";
import wizardReducer, { wizardReset } from "@web/features/wizard/wizardSlice";
import { clearDrafts } from "../ui/drafts";

/** The app's Redux store; `onSessionRefused` hears of every 401. */
export function createAppStore(onSessionRefused: () => void) {
  const refusals: Middleware = () => (next) => (action) => {
    const result = next(action);
    if (isRejected(action) && (action.payload as { code?: unknown } | undefined)?.code === SESSION_EXPIRED_CODE) {
      onSessionRefused();
    }
    return result;
  };
  const store = configureStore({
    reducer: { wizard: wizardReducer, [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (defaults) => defaults().concat(apiSlice.middleware, refusals),
  });
  // Lets the session query ask again when the app comes back to the front.
  setupListeners(store.dispatch);
  return store;
}

export type AppStore = ReturnType<typeof createAppStore>;

/** Forgets what was loaded or typed for the signed-in user. */
export function clearUserData(store: AppStore): void {
  store.dispatch(apiSlice.util.resetApiState());
  store.dispatch(wizardReset());
  clearDrafts();
}
