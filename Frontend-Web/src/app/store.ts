import { configureStore } from "@reduxjs/toolkit";
import { setupListeners } from "@reduxjs/toolkit/query";
import { apiSlice } from "../api/apiSlice";
import { sessionWatcher } from "../api/sessionWatcher";
import wizardReducer from "../features/wizard/wizardSlice";
import appReducer from "./appSlice";

export const store = configureStore({
  reducer: {
    app: appReducer,
    wizard: wizardReducer,
    [apiSlice.reducerPath]: apiSlice.reducer,
  },
  middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware, sessionWatcher),
});

// Lets a query ask again when the window gets the focus (used by the session).
setupListeners(store.dispatch);

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
