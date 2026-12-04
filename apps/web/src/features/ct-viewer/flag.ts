// CT viewer is OFF unless explicitly enabled (build-time env, like other NEXT_PUBLIC_* config).
export const ctViewerEnabled = (): boolean => process.env.NEXT_PUBLIC_CT_VIEWER_ENABLED === 'true';
