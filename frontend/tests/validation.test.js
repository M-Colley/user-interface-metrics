import { describe, expect, it } from 'vitest'
import { MAX_BYTES, validateDimensions, validateFileMeta, validateUrl } from '../src/lib/validation.js'

describe('validateUrl', () => {
  it('accepts http and https', () => {
    expect(validateUrl('https://example.com/a?b=1')).toBeNull()
    expect(validateUrl(' http://localhost:8080 ')).toBeNull()
  })
  it('rejects other input', () => {
    expect(validateUrl('')).not.toBeNull()
    expect(validateUrl('example.com')).not.toBeNull()
    expect(validateUrl('ftp://example.com')).not.toBeNull()
    expect(validateUrl('javascript:alert(1)')).not.toBeNull()
  })
})

describe('validateFileMeta', () => {
  it('checks type and size', () => {
    expect(validateFileMeta({ type: 'image/png', size: 100 })).toBeNull()
    expect(validateFileMeta({ type: 'image/webp', size: MAX_BYTES })).toBeNull()
    expect(validateFileMeta({ type: 'image/gif', size: 100 })).toMatch(/Unsupported/)
    expect(validateFileMeta({ type: 'image/png', size: MAX_BYTES + 1 })).toMatch(/too large/)
    expect(validateFileMeta(null)).not.toBeNull()
  })
})

describe('validateDimensions', () => {
  it('uses per-GUI-type minimums', () => {
    expect(validateDimensions({ width: 1280, height: 800 }, 'desktop')).toBeNull()
    expect(validateDimensions({ width: 1279, height: 800 }, 'desktop')).not.toBeNull()
    expect(validateDimensions({ width: 390, height: 844 }, 'mobile')).toBeNull()
    expect(validateDimensions({ width: 390, height: 843 }, 'mobile')).not.toBeNull()
    expect(validateDimensions({ width: 1280, height: 800 }, 'tablet')).not.toBeNull()
  })
})
