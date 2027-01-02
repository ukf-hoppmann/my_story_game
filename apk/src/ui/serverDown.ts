import { TOOLING_ERROR_CODE, type QueryError } from "@web/api/queryError";

/** No answer from the backend, or one from in front of it: it may be starting. */
export function isServerDown(error: unknown): boolean {
  const { code, status } = (error ?? {}) as Partial<QueryError>;
  return code === TOOLING_ERROR_CODE || status === 502 || status === 503 || status === 504;
}
