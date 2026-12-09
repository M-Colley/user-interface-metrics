import { describe, expect, it } from 'vitest'
import { toCsv, toJson } from '../src/lib/export.js'
import { disabledReason, effectiveSelection } from '../src/lib/metrics.js'

const metrics = { m1: { id: 'm1', name: 'Metric, one' }, m2: { id: 'm2', name: 'Img' } }
const results = {
  m1: { execution_time: 1.5, results: [{ id: 'a', name: 'A "q"', type: 'float', value: 0.5, percentile: 40, judgment: 'good', label: 'Good' }] },
  m2: { execution_time: 2, results: [{ id: 'b', name: 'B', type: 'b64', value: 'AAAA' }] }
}

describe('export', () => {
  it('writes numeric results only to CSV, with escaping', () => {
    const lines = toCsv(results, metrics).trim().split('\r\n')
    expect(lines).toHaveLength(2)
    expect(lines[1]).toBe('m1,"Metric, one",a,"A ""q""",float,0.5,40,good,Good,1.5')
  })
  it('keeps all results in JSON', () => {
    expect(JSON.parse(toJson(results, { version: '3' })).results.m2.results[0].value).toBe('AAAA')
  })
})

describe('metric selection', () => {
  const catalog = { metrics: {
    a: { id: 'a', gui_types: ['desktop'], dom_required: false },
    b: { id: 'b', gui_types: ['desktop', 'mobile'], dom_required: true },
    c: { id: 'c', gui_types: ['desktop', 'mobile'], dom_required: false }
  } }
  const all = { a: true, b: true, c: true }
  it('filters by GUI type and DOM requirement', () => {
    expect(effectiveSelection(catalog, all, 'desktop', 'url')).toEqual(['a', 'b', 'c'])
    expect(effectiveSelection(catalog, all, 'mobile', 'url')).toEqual(['b', 'c'])
    expect(effectiveSelection(catalog, all, 'desktop', 'image')).toEqual(['a', 'c'])
    expect(disabledReason(catalog.metrics.b, 'image')).toMatch(/URL/)
  })
})
