import type { AdminModelOverview, ApplyModelToAllTasksRequest } from "../../api/types";

/** A model as the provider knows it, the same for every task that offers it. */
export type SharedModel = ApplyModelToAllTasksRequest;

function isSame(a: SharedModel, b: SharedModel): boolean {
  return a.provider_id === b.provider_id && a.model_id === b.model_id;
}

/** The models every task offers, in catalog order. */
export function sharedModels({ settings, candidates }: AdminModelOverview): SharedModel[] {
  const distinct = candidates
    .filter((candidate, index) => candidates.findIndex((c) => isSame(c, candidate)) === index)
    .map(({ provider_id, model_id }) => ({ provider_id, model_id }));
  return distinct.filter((model) =>
    settings.every(({ task }) => candidates.some((c) => c.task === task && isSame(c, model))),
  );
}

/** The one model all tasks currently use, or `null` if they differ. */
export function commonModel({ settings, candidates }: AdminModelOverview): SharedModel | null {
  const used = settings.map(({ task, model_ref }) =>
    candidates.find((c) => c.task === task && c.model_ref === model_ref),
  );
  const [first] = used;
  if (!first || !used.every((model) => model !== undefined && isSame(model, first))) {
    return null;
  }
  return { provider_id: first.provider_id, model_id: first.model_id };
}
