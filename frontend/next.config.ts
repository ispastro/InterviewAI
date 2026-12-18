import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server build used by the Docker image.
  output: 'standalone',
  experimental: {
    optimizePackageImports: ['lucide-react', 'recharts', 'framer-motion'],
  },
  compiler: {
    removeConsole: process.env.NODE_ENV === 'production',
  },
};

export default nextConfig;
