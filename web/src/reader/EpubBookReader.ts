import ePub, { type Book, type Contents, type NavItem, type Rendition } from 'epubjs'

import type { LibraApi } from '../api/LibraApi'
import {
  ReaderError,
  type Appearance,
  type BookReader,
  type Chapter,
  type OpenBook,
  type ReaderPosition,
  type TextSize,
} from './BookReader'
import { loadLocations, saveLocations } from './locationsCache'
import { pullInOffPage } from './offPage'
import { pagesAt, type Pages } from './pages'
import { tapFraction } from './tapFraction'

const FONT_SIZES: Record<TextSize, string> = {
  small: '95%',
  medium: '110%',
  large: '130%',
}

/**
 * Warm near-black rather than pure black, the way ink sits on paper. The same value as the
 * app's `text` token, written out because this is injected into the book's own document, where
 * the application's custom properties do not reach.
 */
const PAPER_INK = '#2a2520'

/**
 * Characters between one measured position and the next. epub.js's own examples use this
 * figure. The measurement feeds the percentage on the bar and nothing else.
 */
const CHARS_PER_LOCATION = 1000

const NOWHERE: ReaderPosition = {
  mark: null,
  index: 0,
  progress: null,
  pages: null,
  atStart: true,
  atEnd: false,
}

/**
 * The one part of epub.js's `locations` its own typings get wrong: `locationFromCfi` answers
 * with a position number, not a `Location`.
 */
interface MeasuredLocations {
  locationFromCfi(cfi: string): number
}

/**
 * Re-measuring after the reading area changes width. epub.js takes null for "measure the
 * containing element"; its typings say `number`, and a real 0 collapses the container to
 * nothing — which renders an empty page rather than failing.
 */
interface Resizable {
  resize(width: number | null, height: number | null): void
}

/**
 * Asking epub.js to measure a chapter again. It is private in the typings, but it is the same
 * call epub.js makes itself when an image in the chapter finishes loading.
 */
interface Expandable {
  expand(): void
}

/**
 * What epub.js hands to `relocated`. Its typings call `atStart` and `atEnd` booleans, but it
 * only ever sets them to true, so they arrive undefined the rest of the time.
 */
interface RelocatedLocation {
  start?: { index?: number; cfi?: string }
  atStart?: boolean
  atEnd?: boolean
}

/** Why an open stopped: the book was closed, or opened again, before it was ready. */
class ReaderClosed extends Error {
  constructor() {
    super('The book was closed before it finished opening.')
    this.name = 'ReaderClosed'
  }
}

/** epub.js over the whole archive, fetched once and parsed in the browser. */
export class EpubBookReader implements BookReader {
  private book: Book | null = null
  private rendition: Rendition | null = null
  private watcher: ResizeObserver | null = null
  private listeners: ((position: ReaderPosition) => void)[] = []
  private tapListeners: ((fraction: number) => void)[] = []
  private linkListeners: ((from: ReaderPosition) => void)[] = []
  private current: ReaderPosition = NOWHERE
  private measured: Promise<boolean> = Promise.resolve(false)
  private isMeasured = false
  /** Counts opens and closes, so an open that a close overtook knows to stop. */
  private generation = 0

  constructor(private readonly api: LibraApi) {}

  async open(bookId: number, host: HTMLElement): Promise<OpenBook> {
    const generation = ++this.generation
    // Each wait below is a moment where `destroy()` or a newer `open()` can run. An open that
    // carried on after that drew a second book view into the same host, on top of the live one.
    const overtaken = (): boolean => generation !== this.generation

    const bytes = await this.download(bookId)
    if (overtaken()) throw new ReaderClosed()

    let book: Book
    try {
      book = ePub(bytes)
      await book.ready
    } catch {
      throw new ReaderError('parse', 'This file is not a readable EPUB.')
    }
    if (overtaken()) {
      book.destroy()
      throw new ReaderClosed()
    }
    this.book = book

    // Paginated, with epub.js's default manager. The continuous one reaches a target with
    // `scrollBy` — a move relative to wherever the reader already was — and loads sections in
    // and out underneath it, so the same address landed somewhere different on every open.
    // This one uses `scrollTo`, an absolute position snapped to a page edge.
    const rendition = book.renderTo(host, {
      flow: 'paginated',
      spread: 'auto',
      width: '100%',
      height: '100%',
    })
    this.rendition = rendition
    rendition.on('relocated', (location: RelocatedLocation) => this.report(location))
    // A page in an iframe is a separate document, so a tap on it never reaches the app.
    // epub.js forwards it: `Rendition` registers `passEvents`, which relays every entry in
    // its `DOM_EVENTS` list — `click` among them — back out to here.
    rendition.on('click', (event: MouseEvent, contents: { window: Window | null }) => {
      const fraction = tapFraction(event, contents?.window ?? null, host.getBoundingClientRect())
      if (fraction === null) return
      for (const listener of this.tapListeners) listener(fraction)
    })
    // epub.js follows a link inside the book by itself. Its own `linkClicked` handler is added
    // to each chapter before this one and only queues the jump, so when this runs the place on
    // record is still the page the link leaves.
    rendition.hooks.content.register((contents: Contents) => {
      contents.on('linkClicked', () => {
        const from = this.current
        for (const listener of this.linkListeners) listener(from)
      })
      // epub.js counts a chapter's pages from the box around all of its text, hidden text
      // included. Text a book hides far to the left, as Standard Ebooks does on its title page,
      // would add a run of blank pages.
      if (pullInOffPage(contents.document) > 0) (contents as unknown as Expandable).expand()
    })
    await rendition.display()
    // A close during that wait has already destroyed this book and its view.
    if (overtaken()) throw new ReaderClosed()

    // epub.js watches the window for resizes itself, but its own handler calls `resize()` with
    // no arguments and then writes the string "undefined" as the width, so the page never
    // reflows. Watching the box we own, and telling it to measure that box, is what works.
    this.watcher = new ResizeObserver(() => this.relayout())
    this.watcher.observe(host)

    this.measured = this.measure(book, bookId, bytes.byteLength)

    return {
      title: book.packaging.metadata.title,
      chapters: this.tableOfContents(book),
    }
  }

  async goTo(mark: string): Promise<void> {
    await this.rendition?.display(mark)
  }

  async goToProgress(progress: number): Promise<void> {
    const book = this.book
    if (!book || !(await this.measured)) return

    const cfi = book.locations.cfiFromPercentage(Math.min(1, Math.max(0, progress)))
    // An unmeasured book answers with the number -1 rather than an address, and -1 is truthy.
    if (typeof cfi !== 'string') return
    await this.rendition?.display(cfi)
  }

  async goToChapter(index: number): Promise<void> {
    // By href, not by spine number: a number is accepted and quietly ignored.
    const href = this.book?.spine.get(index)?.href
    if (href) await this.rendition?.display(href)
  }

  async next(): Promise<void> {
    await this.rendition?.next()
  }

  async previous(): Promise<void> {
    await this.rendition?.prev()
  }

  position(): ReaderPosition {
    return this.current
  }

  onTap(listener: (fraction: number) => void): () => void {
    this.tapListeners.push(listener)
    return () => {
      this.tapListeners = this.tapListeners.filter((each) => each !== listener)
    }
  }

  onLinkFollowed(listener: (from: ReaderPosition) => void): () => void {
    this.linkListeners.push(listener)
    return () => {
      this.linkListeners = this.linkListeners.filter((each) => each !== listener)
    }
  }

  onMove(listener: (position: ReaderPosition) => void): () => void {
    this.listeners.push(listener)
    return () => {
      this.listeners = this.listeners.filter((each) => each !== listener)
    }
  }

  setAppearance({ textSize }: Appearance): void {
    const rendition = this.rendition
    if (!rendition) return

    rendition.themes.fontSize(FONT_SIZES[textSize])
    rendition.themes.default({
      body: {
        color: PAPER_INK,
        'line-height': '1.7',
        'text-align': 'justify',
        hyphens: 'auto',
        '-webkit-hyphens': 'auto',
      },
      // Printed books indent the run of a paragraph and do not space them apart. A book that
      // says otherwise in its own stylesheet still wins: none of this carries `!important`.
      p: {
        'line-height': '1.7',
        'text-align': 'justify',
        'text-indent': '1.4em',
        margin: '0',
      },
      'h1 + p, h2 + p, h3 + p, hr + p, blockquote + p': { 'text-indent': '0' },
      'h1, h2, h3, h4': {
        'line-height': '1.3',
        'margin-top': '1.6em',
        'margin-bottom': '0.8em',
        'text-align': 'left',
        hyphens: 'none',
      },
      img: { 'max-width': '100%', height: 'auto' },
    })

    // The screen owns how wide the reading area is, and has already set it.
    this.relayout()
  }

  /**
   * Lays the page out again for the size the reading area is now.
   *
   * Asking epub.js to measure the containing element, rather than handing it numbers: a zero
   * from an element that has not been laid out yet collapses the container to nothing. When
   * the size has not actually changed this returns without doing anything.
   */
  private relayout(): void {
    const rendition = this.rendition
    if (rendition) (rendition as unknown as Resizable).resize(null, null)
  }

  destroy(): void {
    this.generation++
    this.watcher?.disconnect()
    this.watcher = null
    this.listeners = []
    this.tapListeners = []
    this.linkListeners = []
    this.current = NOWHERE
    this.rendition?.destroy()
    this.book?.destroy()
    this.rendition = null
    this.book = null
  }

  /** Turns what epub.js reports into what the screen reads, and tells everyone watching. */
  private report(location: RelocatedLocation): void {
    const cfi = location.start?.cfi
    this.current = {
      mark: cfi ?? null,
      index: location.start?.index ?? 0,
      progress: this.progressAt(cfi),
      pages: this.pagesAt(cfi),
      atStart: location.atStart === true,
      atEnd: location.atEnd === true,
    }
    for (const listener of this.listeners) listener(this.current)
  }

  /** The number for the bar, or null while the book has not been measured. */
  private progressAt(cfi: string | undefined): number | null {
    const book = this.book
    if (!book || !cfi || !this.isMeasured) return null

    const measured = book.locations.percentageFromCfi(cfi)
    if (typeof measured !== 'number' || Number.isNaN(measured)) return null
    return Math.min(1, Math.max(0, measured))
  }

  /**
   * How far through the book in estimated pages, or null while it has not been measured.
   *
   * The measurement marks a position every thousand characters, so the position number and the
   * count of them are a character count in disguise — which is all `pagesAt` needs.
   */
  private pagesAt(cfi: string | undefined): Pages | null {
    const book = this.book
    if (!book || !cfi || !this.isMeasured) return null

    const at = (book.locations as unknown as MeasuredLocations).locationFromCfi(cfi)
    if (typeof at !== 'number' || Number.isNaN(at)) return null
    return pagesAt(
      Math.max(0, at) * CHARS_PER_LOCATION,
      book.locations.length() * CHARS_PER_LOCATION
    )
  }

  /**
   * Measures the book so the bar has a number, reusing the last measurement of the same file.
   *
   * Never rejects. A book that cannot be measured still reads; it shows no percentage. This
   * decides nothing about where the reader goes.
   */
  private async measure(book: Book, bookId: number, byteLength: number): Promise<boolean> {
    try {
      const cached = loadLocations(bookId, byteLength)
      if (cached) {
        book.locations.load(cached)
      } else {
        await book.locations.generate(CHARS_PER_LOCATION)
        saveLocations(bookId, byteLength, book.locations.save())
      }
      this.isMeasured = book.locations.length() > 0
    } catch {
      this.isMeasured = false
    }

    // Say where we are again, so the bar picks up the number it could not show before.
    const rendition = this.rendition
    if (this.isMeasured && rendition) {
      this.report(rendition.currentLocation() as unknown as RelocatedLocation)
    }
    return this.isMeasured
  }

  private async download(bookId: number): Promise<ArrayBuffer> {
    let response: Response
    try {
      // `no-cache` revalidates rather than refetches: the ETag makes an unchanged book cheap,
      // and a stale one impossible. Ids are reused after a delete, so the same address can
      // hold a different book, and the browser will otherwise serve the old one.
      response = await fetch(this.api.fileUrl(bookId), {
        credentials: 'include',
        cache: 'no-cache',
      })
    } catch {
      throw new ReaderError('download', 'Could not reach the server.')
    }
    if (response.status === 404) {
      // The catalog row is there and the file is not. Retrying reads the same empty shelf.
      throw new ReaderError('parse', "This book's file is missing from the library.")
    }
    if (!response.ok) {
      throw new ReaderError('download', 'Could not reach the server.')
    }
    return response.arrayBuffer()
  }

  /**
   * The book's own contents, flattened and resolved to real spine positions.
   *
   * Two things a naive mapping gets wrong on a real book. Entries nest — parts holding
   * chapters — so only the top level would be listed. And an entry's position in the contents
   * is not its position in the spine: front matter is usually absent from the contents
   * entirely, so the third entry is rarely the third section.
   */
  private tableOfContents(book: Book): Chapter[] {
    const chapters: Chapter[] = []

    const walk = (items: NavItem[], depth: number): void => {
      for (const item of items) {
        const index = this.spineIndexOf(book, item.href)
        if (index !== null) chapters.push({ index, label: item.label.trim(), depth })
        if (item.subitems?.length) walk(item.subitems, depth + 1)
      }
    }

    walk(book.navigation?.toc ?? [], 0)
    return chapters
  }

  /** Where `href` sits in the spine, ignoring any fragment after `#`. */
  private spineIndexOf(book: Book, href: string): number | null {
    try {
      const section = book.spine.get(href.split('#')[0])
      return typeof section?.index === 'number' ? section.index : null
    } catch {
      return null
    }
  }
}
