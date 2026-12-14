type Env = Record<string, string | undefined>;

/**
 * Checks the public settings a hosted (e.g. Vercel) build is about to bake into the
 * browser bundle. Returns what is wrong, or null when the deploy can go ahead.
 */
export function deploymentEnvProblem(env: Env): string | null {
  if (env.NEXT_PUBLIC_USE_MOCK_API === "true") return null;
  if (env.NEXT_PUBLIC_API_BASE_URL) return null;
  return "Set NEXT_PUBLIC_API_BASE_URL to the FastAPI origin, or set NEXT_PUBLIC_USE_MOCK_API=true for a demo deploy.";
}
