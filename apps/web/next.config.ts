import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // Next's dev server only allows HMR/asset requests from hosts on this
  // list by default (localhost is implicit, 127.0.0.1 is not, even though
  // it's the same machine) — without this, opening the dev server at
  // 127.0.0.1 silently breaks the HMR websocket and can leave client
  // components un-hydrated.
  allowedDevOrigins: ["localhost", "127.0.0.1"],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
