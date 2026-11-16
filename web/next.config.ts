import type { NextConfig } from "next";

// Same posture as the hoops sibling: everything same-origin, no third-party
// imagery; 'unsafe-inline' covers Next's inline flight scripts. Flip
// Report-Only to enforced CSP once the console stays clean in production.
const CSP = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "media-src 'self'",
  "font-src 'self' data:",
  "connect-src 'self'",
  "worker-src 'self' blob:",
  "frame-src 'none'",
  "frame-ancestors 'none'",
  "object-src 'none'",
  "base-uri 'self'",
].join("; ");

const nextConfig: NextConfig = {
  headers: async () => [
    { source: "/:path*", headers: [{ key: "Content-Security-Policy-Report-Only", value: CSP }] },
  ],
};

export default nextConfig;
