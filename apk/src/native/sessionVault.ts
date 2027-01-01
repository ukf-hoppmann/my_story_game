import { registerPlugin } from "@capacitor/core";

/** Keeps the session, encrypted with a key of the Android Keystore
 *  (`apk/android`, SessionVaultPlugin). */
export interface SessionVault {
  save(token: string): Promise<void>;
  /** null: nothing stored or it cannot be read any more. */
  load(): Promise<string | null>;
  clear(): Promise<void>;
}

const plugin = registerPlugin<{
  save(options: { token: string }): Promise<void>;
  load(): Promise<{ token: string | null }>;
  clear(): Promise<void>;
}>("SessionVault");

export const sessionVault: SessionVault = {
  save: (token) => plugin.save({ token }),
  load: async () => (await plugin.load()).token,
  clear: () => plugin.clear(),
};
