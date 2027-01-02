import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { readStored } from "../utils/storedText";
import { TEXT_SIZE_KEY, readTextSize, type TextSize } from "../utils/textSize";

/** State of the whole app that belongs to no feature. */
interface AppState {
  textSize: TextSize;
}

const appSlice = createSlice({
  name: "app",
  // Lazy, so the stored choice is read when the store is built.
  initialState: (): AppState => ({ textSize: readTextSize(readStored(TEXT_SIZE_KEY)) }),
  reducers: {
    textSizeChosen(state, action: PayloadAction<TextSize>) {
      state.textSize = action.payload;
    },
  },
});

export const { textSizeChosen } = appSlice.actions;
export default appSlice.reducer;
