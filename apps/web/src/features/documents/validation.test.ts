import { describe, expect, it } from 'vitest';
import { checkFile, contentTypeOf, MAX_FILE_BYTES } from './validation';

const f = (name: string, type: string, size = 1000) => ({ name, type, size });

describe('checkFile (BR-010)', () => {
  it('accepts JPG, PNG, HEIC and PDF', () => {
    expect(checkFile(f('a.jpg', 'image/jpeg'))).toBeNull();
    expect(checkFile(f('a.png', 'image/png'))).toBeNull();
    expect(checkFile(f('a.heic', 'image/heic'))).toBeNull();
    expect(checkFile(f('a.pdf', 'application/pdf'))).toBeNull();
  });
  it('falls back to the extension when the browser gives no type (HEIC)', () => {
    expect(contentTypeOf(f('IMG_1.HEIC', ''))).toBe('image/heic');
    expect(checkFile(f('IMG_1.HEIC', ''))).toBeNull();
  });
  it('maps .docx and .json by extension (BR-045)', () => {
    const docx = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
    expect(contentTypeOf(f('a.docx', ''))).toBe(docx);
    expect(contentTypeOf(f('b.JSON', 'application/json'))).toBe('application/fhir+json');
    expect(checkFile(f('a.docx', ''))).toBeNull();
    expect(checkFile(f('b.json', 'application/json'))).toBeNull();
    expect(checkFile(f('b.json', '', MAX_FILE_BYTES + 1))).toBe('tooLarge');
  });
  it('rejects other formats', () => {
    expect(checkFile(f('a.exe', 'application/x-msdownload'))).toBe('badType');
    expect(checkFile(f('a.zip', 'application/zip'))).toBe('badType');
    expect(checkFile(f('a.svg', 'image/svg+xml'))).toBe('badType');
  });
  it('enforces the 20 MB limit at the boundary', () => {
    expect(checkFile(f('a.pdf', 'application/pdf', MAX_FILE_BYTES))).toBeNull();
    expect(checkFile(f('a.pdf', 'application/pdf', MAX_FILE_BYTES + 1))).toBe('tooLarge');
  });
  it('rejects empty files', () => {
    expect(checkFile(f('a.png', 'image/png', 0))).toBe('empty');
  });
});
