import { isRejected, type Middleware } from "@reduxjs/toolkit";
import { apiSlice } from "./apiSlice";
import { SESSION_EXPIRED_CODE } from "./queryError";

/**
 * Asks for the session again as soon as any request was refused with 401, so
 * the whole page learns that the user was signed out, e.g. in another tab.
 */
export const sessionWatcher: Middleware =
  ({ dispatch }) =>
  (next) =>
  (action) => {
    const result = next(action);
    if (
      isRejected(action) &&
      (action.payload as { code?: unknown } | undefined)?.code === SESSION_EXPIRED_CODE
    ) {
      dispatch(apiSlice.util.invalidateTags(["Session"]) as never);
    }
    return result;
  };
