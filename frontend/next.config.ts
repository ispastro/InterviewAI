import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server build used by the Docker image.
  output: 'standalone',
  // Hide the floating dev-only "N" badge; build errors still show as an overlay.
  devIndicators: false,
  experimental: {
    optimizePackageImports: ['lucide-react', 'recharts', 'framer-motion'],
  },
  compiler: {
    removeConsole: process.env.NODE_ENV === 'production',
  },
};

export default nextConfig;
