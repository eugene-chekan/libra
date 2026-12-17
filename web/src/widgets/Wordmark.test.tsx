import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { Wordmark, WORDMARK_SRC } from './Wordmark'

describe('Wordmark', () => {
  it('draws the name from the wordmark file, and reads as "libra"', () => {
    render(<Wordmark height={30} />)

    const image = screen.getByRole('img', { name: 'libra' })
    expect(image).toHaveAttribute('src', WORDMARK_SRC)
  })

  it('keeps the drawing wider than it is tall, at the height it is given', () => {
    render(<Wordmark height={30} />)

    const image = screen.getByRole('img', { name: 'libra' })
    expect(image).toHaveAttribute('height', '30')
    expect(Number(image.getAttribute('width'))).toBeGreaterThan(30)
  })
})
