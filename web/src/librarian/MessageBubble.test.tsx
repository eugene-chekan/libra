import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import type { LibrarianMessage } from '../api/types'
import { bookPath, readerPath } from '../routes'
import { FakeLibrarianService } from './FakeLibrarianService'
import { LibrarianProvider } from './LibrarianProvider'
import { LibrarianServiceProvider } from './LibrarianServiceContext'
import { MessageBubble } from './MessageBubble'

function reply(meta: LibrarianMessage['meta']): LibrarianMessage {
  return { id: 1, role: 'librarian', content: 'Here are the passages.', created_at: '', meta }
}

function renderBubble(message: LibrarianMessage) {
  render(
    <MemoryRouter>
      <LibrarianServiceProvider service={new FakeLibrarianService()}>
        <LibrarianProvider>
          <MessageBubble message={message} />
        </LibrarianProvider>
      </LibrarianServiceProvider>
    </MemoryRouter>
  )
}

describe('MessageBubble', () => {
  it('quotes every passage of a reply, each with its book and chapter', () => {
    renderBubble(
      reply({
        citations: [
          {
            book_id: 1,
            title: 'Dune',
            chapter_title: 'Chapter 3',
            excerpt: 'The spice must flow…',
          },
          { book_id: 2, title: 'Emma', chapter_title: null, excerpt: 'Emma Woodhouse, handsome…' },
        ],
      })
    )

    const links = screen.getAllByRole('link', { name: /^Cited book/ })
    expect(links.map((link) => link.textContent)).toEqual(['Dune', 'Emma'])
    expect(links[0]).toHaveAttribute('href', '/books/1')
    expect(screen.getByText('The spice must flow…')).toBeInTheDocument()
    expect(screen.getByText('Chapter 3')).toBeInTheDocument()
  })

  it('links each chapter to the reader, at the spine item of its passage', () => {
    renderBubble(
      reply({
        citations: [
          { book_id: 1, title: 'Dune', chapter_title: 'Chapter 3', spine_index: 4 },
          { book_id: 2, title: 'Emma', chapter_title: null, spine_index: 0 },
        ],
      })
    )

    expect(screen.getByRole('link', { name: 'Chapter 3 in the reader' })).toHaveAttribute(
      'href',
      readerPath(1, 4)
    )
    expect(screen.getByRole('link', { name: 'Open in the reader' })).toHaveAttribute(
      'href',
      readerPath(2, 0)
    )
    expect(screen.getByRole('link', { name: 'Cited book: Dune' })).toHaveAttribute(
      'href',
      bookPath(1)
    )
  })

  it('names the chapter of a reply stored before spine items were kept, with no link', () => {
    renderBubble(reply({ citations: [{ book_id: 1, title: 'Dune', chapter_title: 'Chapter 3' }] }))

    expect(screen.getByText('Chapter 3')).not.toHaveAttribute('href')
    expect(screen.queryByRole('link', { name: /in the reader$/ })).not.toBeInTheDocument()
  })

  it('shows a reply stored before the list, with one citation, as one passage', () => {
    renderBubble(reply({ citation: { book_id: 7, title: 'Dune' } }))

    expect(screen.getByRole('link', { name: 'Cited book: Dune' })).toHaveAttribute(
      'href',
      '/books/7'
    )
  })

  it('shows no passage when the reply has none', () => {
    renderBubble(reply({}))

    expect(screen.queryByRole('link', { name: /^Cited book/ })).not.toBeInTheDocument()
  })
})
