import type { NextConfig } from "next";

const backendTarget = process.env.FT_API_TARGET || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // All REST and SSE traffic goes through the Next.js origin, avoiding CORS
  // and keeping bearer / device secrets out of URLs.
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backendTarget}/api/:path*` },
    ];
  },
};

export default nextConfig;
