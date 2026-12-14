import type { NextConfig } from "next";

const config: NextConfig = {
  output: "export",
  trailingSlash: true,
  env: {
    // a public address, not a secret
    NEXT_PUBLIC_API_URL:
      process.env.NEXT_PUBLIC_API_URL ?? "https://zg43iu42mc.execute-api.eu-west-2.amazonaws.com",
  },
};

export default config;
