import { describe, expect, it } from 'vitest'
import { binIndex, buildHistogram, markerPosition, normalizeReference, yAxisMax } from '../src/lib/histogram.js'

const edges = [0, 10, 20, 30, 40]
const ref = { dataset: 'ALEXA_500', n: 100, edges, counts: [5, 50, 30, 15], quartiles: [10, 15, 25], min: 0, max: 40 }

describe('yAxisMax (issue #53)', () => {
  it('is ceil(peak * 1.2)', () => {
    expect(yAxisMax([5, 50, 30])).toBe(60)
    expect(yAxisMax([7])).toBe(9)
  })
  it('stays close to the peak', () => {
    const peak = 333
    expect(yAxisMax([peak])).toBeLessThanOrEqual(Math.ceil(peak * 1.25))
  })
  it('is at least 1', () => {
    expect(yAxisMax([0, 0])).toBe(1)
    expect(yAxisMax([])).toBe(1)
  })
})

describe('markerPosition', () => {
  it('interpolates within a bin', () => {
    expect(markerPosition(15, edges)).toBe(1.5)
    expect(markerPosition(0, edges)).toBe(0)
    expect(markerPosition(40, edges)).toBe(4)
  })
  it('clamps out-of-range values', () => {
    expect(markerPosition(-5, edges)).toBe(0)
    expect(markerPosition(99, edges)).toBe(4)
  })
  it('handles non-uniform edges', () => {
    expect(markerPosition(5, [0, 1, 11])).toBe(1.4)
  })
  it('returns null for NaN', () => {
    expect(markerPosition(NaN, edges)).toBeNull()
  })
})

describe('binIndex', () => {
  it('uses lower-inclusive bins and clamps', () => {
    expect(binIndex(10, edges)).toBe(1)
    expect(binIndex(9.99, edges)).toBe(0)
    expect(binIndex(40, edges)).toBe(3)
    expect(binIndex(1000, edges)).toBe(3)
    expect(binIndex(-1, edges)).toBe(0)
  })
})

describe('normalizeReference / buildHistogram', () => {
  it('rejects malformed data', () => {
    expect(normalizeReference(null)).toBeNull()
    expect(normalizeReference({ edges: [0, 1], counts: [1, 2] })).toBeNull()
    expect(normalizeReference({ edges: [0, 1], counts: [] })).toBeNull()
    expect(buildHistogram({}, 1)).toBeNull()
  })
  it('builds all chart inputs', () => {
    const h = buildHistogram(ref, 15)
    expect(h.counts).toEqual([5, 50, 30, 15])
    expect(h.labels).toHaveLength(4)
    expect(h.yMax).toBe(60)
    expect(h.valueBin).toBe(1)
    expect(h.marker).toBe(1.5)
    expect(h.quartileMarkers).toEqual([1, 1.5, 2.5])
    expect(h.outOfRange).toBe(false)
    expect(buildHistogram(ref, 100).outOfRange).toBe(true)
  })
})
