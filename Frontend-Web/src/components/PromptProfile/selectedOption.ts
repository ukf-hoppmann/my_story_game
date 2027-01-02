import type { PromptProfileCategory } from "../../api/types";

/** The option a category shows as chosen: the catalog's default until one is
 *  picked; with `allowUnset` an empty value stays empty. */
export function selectedOption(category: PromptProfileCategory, value: string, allowUnset?: boolean): string {
  return allowUnset ? value : value || category.default_option_id;
}
