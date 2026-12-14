/** Turns a failed call into a message that is safe and useful to show the user. */
export function describeError(_cause: unknown, fallback: string): string {
  return fallback;
}
