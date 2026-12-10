import { expect, test } from '@playwright/test'

import { buildMalformedEpub, buildMinimalEpub } from './epubFixture'

/**
 * Add Book, against a real backend. The component suite covers the modal's
 * own logic against `FakeLibraApi`; what only a real server can show is that
 * `POST /api/books/upload` actually parses a file's bytes rather than trusting
 * whatever the fake was told to say, and that the three failure shapes the
 * endpoint can answer with (415, 413, 422) reach the screen as the server's
 * own words.
 */
test.describe('Add Book, in a real browser', () => {
  test('drops a real EPUB, shows what the server parsed, and lands it in the library', async ({
    page,
  }) => {
    const title = `E2E Add Book ${Date.now()}`
    const epub = buildMinimalEpub({ title, author: 'E2E Author' })

    await page.goto('/library')
    await page.getByRole('button', { name: 'Add Book' }).click()
    await page.getByLabel(/drag an epub here/i).setInputFiles({
      name: 'upload.epub',
      mimeType: 'application/epub+zip',
      buffer: epub,
    })

    await expect(page.getByLabel('Title')).toHaveValue(title)
    await expect(page.getByLabel('Author')).toHaveValue('E2E Author')

    // The file declares no year, so this is typed by hand, and Done alone has to save it.
    await expect(page.getByLabel('Year')).toHaveValue('')
    await page.getByLabel('Year').fill('1839')
    await page.getByRole('button', { name: 'Done' }).click()

    await expect(page).toHaveURL(/\/library$/)
    await page.getByRole('link', { name: new RegExp(title) }).click()
    await expect(page.getByText(/EPUB\s+·\s+1839/)).toBeVisible()
  })

  test('adds two real EPUBs at once and lists both', async ({ page }) => {
    const stamp = Date.now()
    const titles = [`E2E Batch One ${stamp}`, `E2E Batch Two ${stamp}`]

    await page.goto('/library')
    await page.getByRole('button', { name: 'Add Book' }).click()
    await page.getByLabel(/drag an epub here/i).setInputFiles(
      titles.map((title, index) => ({
        name: `batch-${index}.epub`,
        mimeType: 'application/epub+zip',
        buffer: buildMinimalEpub({ title, author: 'E2E Author' }),
      }))
    )

    const files = page.getByRole('list', { name: 'Files' })
    await expect(files.getByText('Added', { exact: true })).toHaveCount(2)
    for (const title of titles) {
      await expect(files.getByRole('link', { name: title })).toBeVisible()
    }

    await page.getByRole('button', { name: 'Done' }).click()
    for (const title of titles) {
      await expect(page.getByRole('link', { name: new RegExp(title) })).toBeVisible()
    }
  })

  test('takes an EPUB dragged onto the visible drop zone', async ({ page }) => {
    const title = `E2E Drag Drop ${Date.now()}`
    const bytes = [...buildMinimalEpub({ title, author: 'E2E Author' })]

    await page.goto('/library')
    await page.getByRole('button', { name: 'Add Book' }).click()
    const zone = await page.getByText(/drag an epub here/i).boundingBox()
    if (!zone) throw new Error('The drop zone is not on screen')

    // A real drag goes to the element under the pointer, and the browser fires
    // `drop` there only if `dragover` was cancelled first.
    const accepted = await page.evaluate(
      ({ x, y, bytes }) => {
        const target = document.elementFromPoint(x, y)
        if (!target) return false
        const data = new DataTransfer()
        data.items.add(new File([new Uint8Array(bytes)], 'dragged.epub'))
        const over = new DragEvent('dragover', {
          dataTransfer: data,
          bubbles: true,
          cancelable: true,
        })
        target.dispatchEvent(over)
        if (!over.defaultPrevented) return false
        target.dispatchEvent(
          new DragEvent('drop', { dataTransfer: data, bubbles: true, cancelable: true })
        )
        return true
      },
      { x: zone.x + zone.width / 2, y: zone.y + zone.height / 2, bytes }
    )

    expect(accepted).toBe(true)
    await expect(page.getByLabel('Title')).toHaveValue(title)
  })

  test('refuses a non-EPUB with the server’s own sentence', async ({ page }) => {
    await page.goto('/library')
    await page.getByRole('button', { name: 'Add Book' }).click()
    await page.getByLabel(/drag an epub here/i).setInputFiles({
      name: 'notes.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('not an epub'),
    })

    await expect(page.getByText('Only .epub files are supported in this phase')).toBeVisible()
    // Left in the drop step, not advanced to a confirmation for nothing.
    await expect(page.getByLabel(/drag an epub here/i)).toBeVisible()
  })

  test('refuses a file that is a zip but not a usable EPUB', async ({ page }) => {
    await page.goto('/library')
    await page.getByRole('button', { name: 'Add Book' }).click()
    await page.getByLabel(/drag an epub here/i).setInputFiles({
      name: 'broken.epub',
      mimeType: 'application/epub+zip',
      buffer: buildMalformedEpub(),
    })

    await expect(page.getByText(/Invalid EPUB/)).toBeVisible()
  })
})
