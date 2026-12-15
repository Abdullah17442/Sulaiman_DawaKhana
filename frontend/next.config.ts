import type { NextConfig } from "next";
import { deploymentEnvProblem } from "./deployment-env";

// On Vercel, refuse to build a site whose browser code could not reach its API.
if (process.env.VERCEL === "1") {
  const problem = deploymentEnvProblem(process.env);
  if (problem) throw new Error(`Deployment settings: ${problem}`);
}

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

const nextConfig: NextConfig = {
  turbopack: { root: process.cwd() },
  // Dev only: allow opening the dev server from a LAN address (e.g. a phone on the same Wi-Fi).
  // Ranges, because the router can give this machine a new address at any time.
  allowedDevOrigins: ["192.168.*.*", "10.*.*.*", "172.*.*.*"],
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
