'use client';

import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';
import { getAnatomy } from '@/lib/api/anatomy';
import { BodyViewer, type BodyViewerProps } from './BodyViewer';
import { planVariants, type Profile } from './variants';

const NO_PROFILE: Profile = {};

/**
 * BodyViewer with the profile's confirmed anatomy (organ status, devices, variants).
 * `profile` stays empty until the profile API exposes sex/age/height/weight: the default template is used.
 * While loading or on error the plain viewer is shown, never a guess.
 */
export function ProfileBodyViewer({ profileId, profile = NO_PROFILE, ...rest }: Omit<BodyViewerProps, 'plan'> & { profileId: string; profile?: Profile }) {
  const q = useQuery({ queryKey: ['anatomy', profileId], queryFn: () => getAnatomy(profileId) });
  const plan = useMemo(() => (q.data ? planVariants(profile, q.data) : undefined), [q.data, profile]);
  return <BodyViewer {...rest} plan={plan} />;
}
