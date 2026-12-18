'use client';

import { MotionConfig } from 'framer-motion';
import type { ReactNode } from 'react';

/**
 * Honors the visitor's "reduce motion" setting for every animation on the page.
 * Movement is dropped and only fades remain, and server and client render the same markup.
 */
export function MotionProvider({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
