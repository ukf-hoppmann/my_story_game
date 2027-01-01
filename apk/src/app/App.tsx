import { useSyncExternalStore } from "react";
import { Provider } from "react-redux";
import { useTranslation } from "react-i18next";
import { Start } from "../screens/Start/Start";
import { Unlock } from "../screens/Unlock/Unlock";
import { Waiting } from "../screens/Waiting/Waiting";
import type { SessionController } from "./sessionController";
import { SignedIn } from "./SignedIn";
import type { AppStore } from "./store";
import { useOnline } from "./useOnline";
import "./App.css";

function Screens({ controller }: { controller: SessionController }) {
  const { t } = useTranslation();
  const state = useSyncExternalStore(controller.subscribe, controller.state);
  const view = useSyncExternalStore(controller.subscribe, controller.view);
  const online = useOnline();
  const signIn = () => void controller.signIn();

  function cover() {
    if (state.status === "starting") return <Waiting message={t("requireAuth.checking")} />;
    if (state.status === "signingOut") return <Waiting message={t("app.signingOut")} />;
    if (state.status === "signedIn") return null;
    if (state.status === "locked") {
      return (
        <Unlock
          exchanging={state.exchanging ?? false}
          loginFailed={state.notice === "loginFailed"}
          onUnlock={() => void controller.unlock()}
          onSignIn={signIn}
        />
      );
    }
    if (!online) return <Waiting message={t("app.offline")} />;
    return <Start notice={state.status === "signedOut" ? state.notice : undefined} onSignIn={signIn} />;
  }

  return (
    <>
      {/* Behind the lock the screens stay as they were, unseen and untouchable. */}
      {view !== null && (
        <div key={view} className="app-view" inert={state.status === "locked"}>
          <SignedIn controller={controller} />
        </div>
      )}
      {cover()}
    </>
  );
}

export function App({ controller, store }: { controller: SessionController; store: AppStore }) {
  return (
    <Provider store={store}>
      <Screens controller={controller} />
    </Provider>
  );
}
