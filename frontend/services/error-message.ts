import { ApiClientError } from "@/services/api-client";

/** Turns a failed call into a message that is safe and useful to show the user. */
export function describeError(cause: unknown, fallback: string): string {
  if (cause instanceof ApiClientError) return cause.message;
  return fallback;
}
