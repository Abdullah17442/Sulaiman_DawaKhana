import { ApiClientError } from "@/services/api-client";

/** Turns a failed call into a message that is safe and useful to show the user. */
export function describeError(cause: unknown, fallback: string): string {
  if (cause instanceof ApiClientError) {
    if (cause.status >= 500) return "The assistant is temporarily unavailable. Please try again in a moment.";
    return cause.message;
  }
  return fallback;
}
