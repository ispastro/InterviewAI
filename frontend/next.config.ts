import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server build used by the Docker image.
  output: 'standalone',
  // Hide the floating dev-only "N" badge; build errors still show as an overlay.
  devIndicators: false,
  // Keep local development from writing generated instructions into the repository.
  agentRules: false,
  experimental: {
    agentUpgrade: false,
    optimizePackageImports: ['lucide-react', 'recharts', 'framer-motion'],
  },
  compiler: {
    removeConsole: process.env.NODE_ENV === 'production',
  },
};

export default nextConfig;
