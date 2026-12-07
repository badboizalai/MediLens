import { join } from 'node:path';
import { LegacyESLint } from 'eslint/use-at-your-own-risk';
import { describe, expect, it } from 'vitest';

// R17-09. SEC-AP-03 / FE-SEC-03: the repo ESLint config (.eslintrc.json) must fail on raw HTML sinks
// everywhere except the one allowlisted static <style> in components/ui/index.tsx.
const WEB = join(__dirname, '../..');
const lint = async (code: string, file: string) => {
  const eslint = new LegacyESLint({ cwd: WEB });
  const [res] = await eslint.lintText(code, { filePath: join(WEB, file) });
  return (res.messages as Array<{ ruleId: string }>).map((m) => m.ruleId);
};
const dsih = `export const A = ({ h }: { h: string }) => <div dangerouslySetInnerHTML={{ __html: h }} />;\n`;

describe('SEC-AP-03 lint rules fire on HTML sinks', () => {
  it('dangerouslySetInnerHTML is an error outside the allowlist', async () => {
    expect(await lint(dsih, 'src/features/x/Bad.tsx')).toContain('react/no-danger');
  });
  it('is allowed only in the allowlisted file', async () => {
    expect(await lint(dsih, 'src/components/ui/index.tsx')).not.toContain('react/no-danger');
  });
  it.each([
    ['el.innerHTML = x;', 'no-restricted-syntax'],
    ['el.outerHTML = x;', 'no-restricted-syntax'],
    ['el.insertAdjacentHTML("beforeend", x);', 'no-restricted-syntax'],
    ['document.write(x);', 'no-restricted-syntax'],
    ['eval(x);', 'no-eval'],
    ['new Function(x);', 'no-new-func'],
    ['setTimeout("x()", 1);', 'no-implied-eval'],
  ])('%s fails with %s', async (code, rule) => {
    expect(await lint(`${code}\nexport {};\n`, 'src/features/x/bad.ts')).toContain(rule);
  });
  it('plain code is clean', async () => {
    expect(await lint('export const a = 1;\n', 'src/features/x/ok.ts')).toEqual([]);
  });
});
