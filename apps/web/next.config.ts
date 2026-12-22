import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Lets a phone on the same Wi-Fi load the dev server, e.g.
  // DEV_ALLOWED_ORIGINS=192.168.1.101 npm run dev -- -H 0.0.0.0
  allowedDevOrigins: process.env.DEV_ALLOWED_ORIGINS?.split(",").map((o) => o.trim()) ?? [],
};

export default nextConfig;
