/** Redux hooks for features: they require only the `wizard` part of a store,
 *  so every store with that part can use them (see `wizardSlice`). */
import type { Dispatch } from "@reduxjs/toolkit";
import { useDispatch, useSelector } from "react-redux";
import type wizardReducer from "./wizardSlice";

interface WizardRootState {
  wizard: ReturnType<typeof wizardReducer>;
}

export const useWizardDispatch = useDispatch.withTypes<Dispatch>();
export const useWizardSelector = useSelector.withTypes<WizardRootState>();
