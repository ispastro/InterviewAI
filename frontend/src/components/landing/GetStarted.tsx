'use client';

import { useSessionToken } from '@/lib/session';
import { PrimaryButton } from './ui';

/** "Get started" for visitors; signed-in people go straight to their plans. */
export function GetStarted({ size, light }: { size?: 'sm' | 'md'; light?: boolean }) {
  const signedIn = Boolean(useSessionToken());
  return (
    <PrimaryButton href={signedIn ? '/dashboard' : '/register'} size={size} light={light}>
      {signedIn ? 'Dashboard' : 'Get started'}
    </PrimaryButton>
  );
}
