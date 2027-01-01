import { registerPlugin } from "@capacitor/core";

/** What the vault holds, as far as it can be had now. */
export type StoredSession =
  | { status: "ready"; token: string }
  /** Nothing is stored. */
  | { status: "none" }
  /** The user did not unlock; the session is still there. */
  | { status: "cancelled" }
  /** It cannot be read any more, e.g. because the screen lock was removed. */
  | { status: "unreadable" };

/** Keeps the session, encrypted with a key of the Android Keystore
 *  (`apk/android`, SessionVaultPlugin). From Android 11 on a device with a
 *  screen lock only a fingerprint, face or the lock itself releases it. */
export interface SessionVault {
  /** Stores without asking the user. */
  save(token: string): Promise<void>;
  /** Whether `load` asks the user to unlock. */
  needsUnlock(): Promise<boolean>;
  load(): Promise<StoredSession>;
  clear(): Promise<void>;
}

const plugin = registerPlugin<{
  save(options: { token: string }): Promise<void>;
  needsUnlock(): Promise<{ needsUnlock: boolean }>;
  load(): Promise<StoredSession>;
  clear(): Promise<void>;
}>("SessionVault");

export const sessionVault: SessionVault = {
  save: (token) => plugin.save({ token }),
  needsUnlock: async () => (await plugin.needsUnlock()).needsUnlock,
  load: () => plugin.load(),
  clear: () => plugin.clear(),
};
