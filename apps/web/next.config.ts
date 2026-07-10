import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: ["@intel/shared-types", "@intel/ui"],
};

export default nextConfig;
