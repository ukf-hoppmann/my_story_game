import { createContext } from "react";

/** Who is signed in, for the menu; app/SignedIn provides it. */
export interface Account {
  username: string | undefined;
  appVersion: string;
  signOut: () => void;
}

export const AccountContext = createContext<Account>({ username: undefined, appVersion: "", signOut: () => {} });
