// Production CSP has no 'unsafe-eval'; zod 4's JIT probe (`new Function`) would raise a CSP violation.
// Zod's `config()` just assigns into this global object (core.js `globalConfig`). Setting it directly avoids
// importing `config` (or any side effect inside lib/zod.ts), which kept all of zod and its locales in first-load
// JS (+75 KB gzip, R11-D03). Next runs this file in the browser before the app code.
// shortcut: relies on zod's internal global name; src/__tests__/zod-jitless.test.ts fails if a zod upgrade renames it.
const g = globalThis as { __zod_globalConfig?: { jitless?: boolean } };
(g.__zod_globalConfig ??= {}).jitless = true;
