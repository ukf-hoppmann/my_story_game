import { Browser } from "@capacitor/browser";

/** The browser window over the app (Custom Tab); the login page never opens in
 *  the app's own web view. */
export interface LoginWindow {
  open(url: string): Promise<void>;
  close(): Promise<void>;
  /** The user closed the window. */
  onClosed(listener: () => void): void;
}

export const loginWindow: LoginWindow = {
  open: (url) => Browser.open({ url }),
  // Nothing to do when the way back into the app has already closed it.
  close: () => Browser.close().catch(() => {}),
  onClosed: (listener) => void Browser.addListener("browserFinished", listener),
};
