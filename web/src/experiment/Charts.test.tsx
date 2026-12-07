import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { fakeExperimentOverview } from '../api/fakeExperiment'
import { CurveChart, RecallChart } from './Charts'

const overview = fakeExperimentOverview()

describe('RecallChart', () => {
  it('draws a bar for each method and genre, and names one when pointed at', () => {
    const { container } = render(<RecallChart rows={overview.recall} />)

    // Six methods, two genres; the "all" rows are in the table, not the chart.
    expect(container.querySelectorAll('svg path')).toHaveLength(12)
    expect(screen.getByText('fiction')).toBeInTheDocument()

    fireEvent.pointerEnter(container.querySelectorAll('svg rect')[0]!)

    expect(screen.getByRole('status')).toHaveTextContent('bm25, fiction')
    expect(screen.getByRole('status')).toHaveTextContent('95% interval 0.550 to 0.650')
  })
})

describe('CurveChart', () => {
  it('draws a line for each method, and lists every value at the k pointed at', () => {
    const curves = overview.curves.filter((curve) => curve.set === 'all')
    const { container } = render(<CurveChart curves={curves} />)
    const svg = screen.getByRole('img', { name: /recall at k/ })
    expect(container.querySelectorAll('polyline')).toHaveLength(6)
    // jsdom lays nothing out, so the chart is given a size here.
    svg.getBoundingClientRect = () => ({ left: 0, width: 640 }) as DOMRect

    fireEvent.pointerMove(svg, { clientX: 40 })

    const tip = screen.getByRole('status')
    expect(tip).toHaveTextContent('recall@1')
    // The best method first: in the fake, `all`.
    expect(tip.textContent).toMatch(/recall@1all: 0\.550/)
  })
})
