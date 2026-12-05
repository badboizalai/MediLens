import { z } from 'zod';

// Production CSP has no 'unsafe-eval'; zod 4's JIT probe (`new Function`) would raise a CSP violation.
z.config({ jitless: true });

export { z };
