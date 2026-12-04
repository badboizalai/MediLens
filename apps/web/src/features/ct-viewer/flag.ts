import { useQuery } from '@tanstack/react-query';
import { getFlags } from '@/lib/api/flags';

/** CT viewer is OFF unless the API says true: loading and error both fail closed. Needs a QueryClientProvider above. */
export const useCtViewerEnabled = (): boolean =>
  useQuery({ queryKey: ['flags'], queryFn: getFlags, staleTime: 60_000, retry: false }).data?.ct_viewer === true;
