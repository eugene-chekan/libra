import { useState, type PointerEvent } from 'react'

import {
  EXPERIMENT_METHODS,
  type ExperimentCurve,
  type ExperimentMethod,
  type ExperimentRecall,
} from '../api/types'
import { GENRE_COLOURS, METHOD_COLOURS, share } from './methods'
import styles from './Charts.module.css'

const GENRES = ['fiction', 'non-fiction'] as const
const WIDTH = 640
const HEIGHT = 280
const LEFT = 40
const RIGHT = 12
const TOP = 12
const BOTTOM = 44
const PLOT_W = WIDTH - LEFT - RIGHT
const PLOT_H = HEIGHT - TOP - BOTTOM
const TICKS = [0, 0.2, 0.4, 0.6, 0.8, 1]

function y(value: number): number {
  return TOP + PLOT_H * (1 - value)
}

/** The y axis: recessive grid lines and their labels. */
function Grid() {
  return (
    <g aria-hidden="true">
      {TICKS.map((tick) => (
        <g key={tick}>
          <line className={styles.grid} x1={LEFT} x2={WIDTH - RIGHT} y1={y(tick)} y2={y(tick)} />
          <text className={styles.tick} x={LEFT - 6} y={y(tick)} textAnchor="end" dy="0.32em">
            {tick.toFixed(1)}
          </text>
        </g>
      ))}
    </g>
  )
}

/** A colour swatch and a name, for a legend. */
function Legend({ items }: { items: { name: string; colour: string }[] }) {
  return (
    <ul className={styles.legend}>
      {items.map(({ name, colour }) => (
        <li key={name}>
          <span className={styles.swatch} style={{ background: colour }} aria-hidden="true" />
          {name}
        </li>
      ))}
    </ul>
  )
}

interface Tip {
  x: number
  y: number
  lines: string[]
}

/** The hover box; positioned in the chart's own coordinates, as a share of its size. */
function Tooltip({ tip }: { tip: Tip | null }) {
  if (!tip) return null
  return (
    <div
      className={styles.tooltip}
      style={{
        left: `${(tip.x / WIDTH) * 100}%`,
        top: `${(tip.y / HEIGHT) * 100}%`,
        // Near the right edge the box opens to the left, so it stays inside the chart.
        transform: tip.x > WIDTH * 0.6 ? 'translate(calc(-100% - 10px), 0)' : 'translate(10px, 0)',
      }}
      role="status"
    >
      {tip.lines.map((line, i) => (
        <div key={i} className={i === 0 ? styles.tooltipTitle : undefined}>
          {line}
        </div>
      ))}
    </div>
  )
}

/**
 * recall@10 of each method, a bar for each genre, with its 95% interval as a whisker.
 * The table beside it holds the same numbers.
 */
export function RecallChart({ rows }: { rows: ExperimentRecall[] }) {
  const [tip, setTip] = useState<Tip | null>(null)
  const group = PLOT_W / EXPERIMENT_METHODS.length
  const bar = Math.min(28, (group - 16) / 2)

  return (
    <figure className={styles.figure}>
      <Legend items={GENRES.map((genre) => ({ name: genre, colour: GENRE_COLOURS[genre] }))} />
      <div className={styles.frame} onPointerLeave={() => setTip(null)}>
        <svg
          className={styles.svg}
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label="recall@10 of each method by genre, with 95% intervals"
        >
          <Grid />
          {EXPERIMENT_METHODS.map((method, i) => {
            const centre = LEFT + group * (i + 0.5)
            return (
              <g key={method}>
                {GENRES.map((genre, j) => {
                  const row = rows.find((r) => r.method === method && r.genre === genre)
                  if (!row) return null
                  const x = centre + (j === 0 ? -bar - 1 : 1)
                  const mid = x + bar / 2
                  const show = () =>
                    setTip({
                      x: mid,
                      y: y(row.high),
                      lines: [
                        `${method}, ${genre}`,
                        `recall@10 ${share(row.recall)}`,
                        `95% interval ${share(row.low)} to ${share(row.high)}`,
                        `${row.questions} questions`,
                      ],
                    })
                  return (
                    <g key={genre}>
                      <path
                        d={barPath(x, y(row.recall), bar, y(0) - y(row.recall))}
                        fill={GENRE_COLOURS[genre]}
                      />
                      <line
                        className={styles.whisker}
                        x1={mid}
                        x2={mid}
                        y1={y(row.low)}
                        y2={y(row.high)}
                      />
                      <line
                        className={styles.whisker}
                        x1={mid - 4}
                        x2={mid + 4}
                        y1={y(row.high)}
                        y2={y(row.high)}
                      />
                      <line
                        className={styles.whisker}
                        x1={mid - 4}
                        x2={mid + 4}
                        y1={y(row.low)}
                        y2={y(row.low)}
                      />
                      <rect
                        className={styles.hit}
                        x={x - 1}
                        y={TOP}
                        width={bar + 2}
                        height={PLOT_H}
                        onPointerEnter={show}
                        aria-hidden="true"
                      />
                    </g>
                  )
                })}
                <MethodLabel x={centre} method={method} />
              </g>
            )
          })}
        </svg>
        <Tooltip tip={tip} />
      </div>
    </figure>
  )
}

/** A bar with its top corners rounded and its base square on the axis. */
function barPath(x: number, top: number, width: number, height: number): string {
  const r = Math.min(4, width / 2, height)
  return [
    `M${x},${top + height}`,
    `V${top + r}`,
    `Q${x},${top} ${x + r},${top}`,
    `H${x + width - r}`,
    `Q${x + width},${top} ${x + width},${top + r}`,
    `V${top + height}`,
    'Z',
  ].join(' ')
}

/** A method's name under its bars, broken after each "+" so long names fit. */
function MethodLabel({ x, method }: { x: number; method: string }) {
  const parts = method.split('+')
  return (
    <text className={styles.label} x={x} y={HEIGHT - BOTTOM + 16} textAnchor="middle">
      {parts.map((part, i) => (
        <tspan key={part} x={x} dy={i === 0 ? 0 : '1.2em'}>
          {i < parts.length - 1 ? `${part}+` : part}
        </tspan>
      ))}
    </text>
  )
}

/**
 * recall@k for k = 1 to the curves' length, one line for each method. Moving over the chart
 * shows every method's value at the nearest k.
 */
export function CurveChart({ curves }: { curves: ExperimentCurve[] }) {
  const [k, setK] = useState<number | null>(null)
  const length = Math.max(1, ...curves.map((c) => c.values.length))
  const x = (index: number) => LEFT + (PLOT_W * index) / Math.max(1, length - 1)
  const ordered = EXPERIMENT_METHODS.map((method) =>
    curves.find((c) => c.method === method)
  ).filter((c): c is ExperimentCurve => c !== undefined)

  function onMove(event: PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect()
    const inChart = ((event.clientX - box.left) / box.width) * WIDTH
    const index = Math.round(((inChart - LEFT) / PLOT_W) * (length - 1))
    setK(Math.min(length - 1, Math.max(0, index)))
  }

  const tip: Tip | null =
    k === null
      ? null
      : {
          x: x(k),
          y: TOP,
          lines: [
            `recall@${k + 1}`,
            ...[...ordered]
              .sort((a, b) => (b.values[k] ?? 0) - (a.values[k] ?? 0))
              .map((c) => `${c.method}: ${share(c.values[k] ?? 0)}`),
          ],
        }

  return (
    <figure className={styles.figure}>
      <Legend
        items={ordered.map((c) => ({
          name: c.method,
          colour: METHOD_COLOURS[c.method as ExperimentMethod],
        }))}
      />
      <div className={styles.frame} onPointerLeave={() => setK(null)}>
        <svg
          className={styles.svg}
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label={`recall at k from 1 to ${length}, one line for each method`}
          onPointerMove={onMove}
        >
          <Grid />
          {[1, 5, 10, 15, 20]
            .filter((tick) => tick <= length)
            .map((tick) => (
              <text
                key={tick}
                className={styles.tick}
                x={x(tick - 1)}
                y={HEIGHT - BOTTOM + 16}
                textAnchor="middle"
                aria-hidden="true"
              >
                {tick}
              </text>
            ))}
          <text
            className={styles.label}
            x={LEFT + PLOT_W / 2}
            y={HEIGHT - 8}
            textAnchor="middle"
            aria-hidden="true"
          >
            k: how many passages are read
          </text>
          {k !== null && (
            <line className={styles.crosshair} x1={x(k)} x2={x(k)} y1={TOP} y2={y(0)} />
          )}
          {ordered.map((curve) => (
            <g key={curve.method}>
              <polyline
                className={styles.line}
                stroke={METHOD_COLOURS[curve.method as ExperimentMethod]}
                points={curve.values.map((v, i) => `${x(i)},${y(v)}`).join(' ')}
              />
              {k !== null && (
                <circle
                  className={styles.dot}
                  cx={x(k)}
                  cy={y(curve.values[k] ?? 0)}
                  r={4}
                  fill={METHOD_COLOURS[curve.method as ExperimentMethod]}
                />
              )}
            </g>
          ))}
        </svg>
        <Tooltip tip={tip} />
      </div>
    </figure>
  )
}
