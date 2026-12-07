import type { ExperimentMethod } from '../api/types'

/** What each method reads, in one short line. */
export const METHOD_TEXT: Record<ExperimentMethod, string> = {
  bm25: 'Words: the passages that share the most words with the question (SQLite BM25).',
  dense: 'Meaning: the passages whose embedding is closest to the question’s embedding.',
  'bm25+dense': 'Words and meaning: the two lists merged by rank (RRF). The usual baseline.',
  descriptors:
    'Descriptors: the LLM writes 5 short phrases for the question and 8 for each passage; the passages whose phrases match best.',
  'dense+descriptors':
    'Meaning and descriptors merged by rank (RRF). The method the diploma tests.',
  all: 'All three lists merged by rank (RRF). An extra row, not a hypothesis.',
}

/** Whether a method needs the LLM's descriptors. */
export function usesDescriptors(method: string): boolean {
  return method.includes('descriptors') || method === 'all'
}

/**
 * One colour per method, always in this order, so a method keeps its colour in every chart.
 * The first six slots of the validated reference palette (light mode).
 */
export const METHOD_COLOURS: Record<ExperimentMethod, string> = {
  bm25: '#257de0',
  dense: '#f47230',
  'bm25+dense': '#00b894',
  descriptors: '#f2a600',
  'dense+descriptors': '#ee7fac',
  all: '#008a17',
}

/** One colour per genre: the first two slots of the same palette. */
export const GENRE_COLOURS: Record<'fiction' | 'non-fiction', string> = {
  fiction: '#257de0',
  'non-fiction': '#f47230',
}

/** A share as a number with three decimals, as the report prints it. */
export function share(value: number): string {
  return value.toFixed(3)
}

/** A difference of two shares, in percentage points with a sign. */
export function points(value: number): string {
  const rounded = (value * 100).toFixed(1)
  return value > 0 ? `+${rounded}` : rounded
}

/** A p-value: four decimals, or "< 0.0001". */
export function pValue(value: number): string {
  return value < 0.0001 ? '< 0.0001' : value.toFixed(4)
}
