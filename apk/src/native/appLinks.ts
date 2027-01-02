import { App } from "@capacitor/app";

/** Addresses of the app's own scheme that Android hands to it. */
export interface AppLinks {
  /** The one the app was started with, if any. */
  launchUrl(): Promise<string | undefined>;
  /** Those arriving while the app runs. */
  onOpen(listener: (url: string) => void): void;
}

export const appLinks: AppLinks = {
  launchUrl: async () => (await App.getLaunchUrl())?.url,
  onOpen: (listener) => void App.addListener("appUrlOpen", ({ url }) => listener(url)),
};
