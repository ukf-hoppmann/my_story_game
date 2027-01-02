import { App } from "@capacitor/app";

/** Android's back button or gesture. While someone listens, Android itself
 *  does nothing on it. */
export interface BackButton {
  onPress(listener: () => void): () => void;
  /** Puts the app into the background, as Android does from a first page. */
  leave(): void;
}

export const backButton: BackButton = {
  onPress(listener) {
    const handle = App.addListener("backButton", listener);
    return () => void handle.then((added) => added.remove());
  },
  leave: () => void App.minimizeApp(),
};
