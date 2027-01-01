import { useSyncExternalStore } from "react";
import { Provider } from "react-redux";
import { useTranslation } from "react-i18next";
import { Start } from "../screens/Start/Start";
import { Waiting } from "../screens/Waiting/Waiting";
import type { SessionController } from "./sessionController";
import { SignedIn } from "./SignedIn";
import type { AppStore } from "./store";
import { useOnline } from "./useOnline";

function Screens({ controller }: { controller: SessionController }) {
  const { t } = useTranslation();
  const state = useSyncExternalStore(controller.subscribe, controller.state);
  const online = useOnline();

  if (state.status === "starting") return <Waiting message={t("requireAuth.checking")} />;
  if (state.status === "signingOut") return <Waiting message={t("app.signingOut")} />;
  if (state.status === "signedIn") return <SignedIn controller={controller} />;
  if (!online) return <Waiting message={t("app.offline")} />;
  return (
    <Start
      notice={state.status === "signedOut" ? state.notice : undefined}
      onSignIn={() => void controller.signIn()}
    />
  );
}

export function App({ controller, store }: { controller: SessionController; store: AppStore }) {
  return (
    <Provider store={store}>
      <Screens controller={controller} />
    </Provider>
  );
}
