import { useEffect } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import type { PromptProfileCatalog } from "../../api/types";
import { fieldChanged, type WizardTextField } from "../../features/wizard/wizardSlice";

/** Maps each prompt-profile catalog category to its wizard-state field.
 *  `CategoryField` only *displays* the catalog default until the user
 *  clicks a badge — without this, an unedited field is submitted as an
 *  empty string (the backend rejects that with 422 string_too_short).
 *  `tone` is `optional: true`: it is never auto-seeded with the catalog
 *  default, since an unset tone is meaningful (the genre's own implied mood
 *  applies undiluted) rather than a placeholder waiting for a real value. */
const CATEGORY_FIELD_MAP: { categoryId: string; field: WizardTextField; optional?: boolean }[] = [
  { categoryId: "genre", field: "genre" },
  { categoryId: "tone", field: "tone", optional: true },
  { categoryId: "prose_style", field: "proseStyle" },
  { categoryId: "perspective", field: "perspective" },
  { categoryId: "pacing", field: "pacing" },
  { categoryId: "length", field: "length" },
  { categoryId: "player_agency", field: "playerAgency" },
  { categoryId: "consequence", field: "consequence" },
  { categoryId: "challenge", field: "challenge" },
  { categoryId: "content_profile", field: "contentProfile" },
];

/** Seeds the wizard state with the catalog's defaults once it loads, for every
 *  field the user hasn't touched yet — synchronizing with the external catalog
 *  data, not deriving a purely local default, so an effect (not "compute
 *  during render") is the right tool here. */
export function useCatalogDefaults(catalog: PromptProfileCatalog | undefined) {
  const dispatch = useAppDispatch();
  const wizard = useAppSelector((state) => state.wizard);

  useEffect(() => {
    if (!catalog) {
      return;
    }
    for (const { categoryId, field, optional } of CATEGORY_FIELD_MAP) {
      if (optional || wizard[field]) {
        continue;
      }
      const category = catalog.categories.find((candidate) => candidate.id === categoryId);
      if (category) {
        dispatch(fieldChanged({ field, value: category.default_option_id }));
      }
    }
    // Only re-run when the catalog itself changes — re-checking on every
    // wizard-field change would fight the user's own edits.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [catalog, dispatch]);
}
