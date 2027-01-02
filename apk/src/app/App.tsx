import { useEffect, useState, useSyncExternalStore } from "react";
import { Provider } from "react-redux";
import { useTranslation } from "react-i18next";
import type { BackButton } from "../native/backButton";
import { Start } from "../screens/Start/Start";
import { Unlock } from "../screens/Unlock/Unlock";
import { Waiting } from "../screens/Waiting/Waiting";
import type { SessionController } from "./sessionController";
import { SignedIn } from "./SignedIn";
import type { AppStore } from "./store";
import { BackContext, createBackStack, type BackStack } from "../ui/back";
import { useOnline } from "../ui/useOnline";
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

/** Android's back button: closes or goes back while signed in, and otherwise
 *  leaves the app; what lies behind the lock stays as it is. */
function useBackButton(controller: SessionController, backButton: BackButton): BackStack {
  const [stack] = useState(createBackStack);
  useEffect(
    () =>
      backButton.onPress(() => {
        if (controller.state().status !== "signedIn" || !stack.press()) backButton.leave();
      }),
    [controller, backButton, stack],
  );
  return stack;
}

export function App({ controller, store, backButton }: { controller: SessionController; store: AppStore; backButton: BackButton }) {
  const stack = useBackButton(controller, backButton);
  return (
    <Provider store={store}>
      <BackContext.Provider value={stack}>
        <Screens controller={controller} />
      </BackContext.Provider>
    </Provider>
  );
}
