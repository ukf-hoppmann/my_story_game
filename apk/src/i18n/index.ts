// The website's texts plus those only the app needs, under `app.`. Every file
// beside this one is merged in, so a new area only adds its own file.
import i18n from "@web/i18n";

const files = import.meta.glob<object>("./*.json", { eager: true, import: "default" });
for (const texts of Object.values(files)) {
  i18n.addResourceBundle("de", "translation", { app: texts }, true, true);
}

export default i18n;
