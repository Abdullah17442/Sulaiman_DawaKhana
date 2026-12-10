import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  turbopack: { root: process.cwd() },
  // Dev only: allow opening the dev server from this machine's LAN address (e.g. a phone on the same Wi-Fi).
  allowedDevOrigins: ["192.168.1.16"],

};

export default nextConfig;
