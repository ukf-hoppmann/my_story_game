import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "@web/api/types";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import { fieldChanged, type WizardTextField } from "@web/features/wizard/wizardSlice";
import { CompassIcon } from "@web/icons";
import { formatOptionLabel } from "@web/utils/formatOptionLabel";
import { genreImage } from "./genreImage";
import { CategoryRow } from "./parts";

function GenreCards({ catalog, value, onSelect }: { catalog: PromptProfileCatalog; value: string; onSelect: (id: string) => void }) {
  const { t } = useTranslation();
  const list = useRef<HTMLDivElement>(null);
  const category = catalog.categories.find((candidate) => candidate.id === "genre");
  const selected = value || category?.default_option_id;

  // A genre picked earlier may be off to the side.
  useEffect(() => {
    const strip = list.current;
    const card = strip?.querySelector<HTMLElement>("[aria-pressed='true']");
    if (strip && card) strip.scrollLeft = card.offsetLeft - (strip.clientWidth - card.offsetWidth) / 2;
  }, []);

  if (!category) return null;
  return (
    <section>
      <h2 className="new-heading" id="new-genre">
        {t("wizard.labels.genre")}
      </h2>
      <div className="genre-cards" role="group" aria-labelledby="new-genre" ref={list}>
        {category.options.map((option) => {
          const image = genreImage(option.id);
          return (
            <button
              key={option.id}
              type="button"
              className="genre-card"
              aria-pressed={option.id === selected}
              onClick={() => onSelect(option.id)}
            >
              {image ? (
                <img src={image} alt="" />
              ) : (
                <span className="genre-card-blank">
                  <CompassIcon aria-hidden="true" />
                </span>
              )}
              <span>{formatOptionLabel(option.id)}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export function WorldStep({ catalog }: { catalog: PromptProfileCatalog }) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);
  const set = (field: WizardTextField) => (value: string) => dispatch(fieldChanged({ field, value }));

  return (
    <>
      <GenreCards catalog={catalog} value={wizard.genre} onSelect={set("genre")} />
      <div className="new-rows">
        <CategoryRow catalog={catalog} id="tone" label={t("wizard.labels.tone")} value={wizard.tone} onSelect={set("tone")} allowUnset />
        <CategoryRow
          catalog={catalog}
          id="content_profile"
          label={t("wizard.labels.contentProfile")}
          value={wizard.contentProfile}
          onSelect={set("contentProfile")}
        />
        <CategoryRow
          catalog={catalog}
          id="perspective"
          label={t("wizard.labels.perspective")}
          value={wizard.perspective}
          onSelect={set("perspective")}
        />
      </div>
      <p className="new-hint">{t("wizard.laterHint")}</p>
    </>
  );
}
