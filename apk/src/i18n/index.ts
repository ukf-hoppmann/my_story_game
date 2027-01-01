// The website's texts plus those only the app needs, under `app.`.
import i18n from "@web/i18n";
import session from "./session.json";

i18n.addResourceBundle("de", "translation", { app: session }, true, true);

export default i18n;
