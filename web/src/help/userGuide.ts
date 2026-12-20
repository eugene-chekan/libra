// The guide is one Markdown file in docs/, read into the build as text. The wheel and the Docker
// image carry it inside the client, so the app needs no file beside it at run time.
import guide from '../../../docs/user-guide.md?raw'

/** The heading the admin part of the guide starts with. */
export const ADMIN_HEADING = '## For admins'

export const USER_GUIDE: string = guide

/** The guide to show: the whole of it for an admin, and without its admin part for a reader. */
export function guideFor(isAdmin: boolean, text: string = USER_GUIDE): string {
  if (isAdmin) return text
  const start = text.indexOf(`\n${ADMIN_HEADING}\n`)
  if (start === -1) return text
  const next = text.indexOf('\n## ', start + 1)
  return text.slice(0, start) + (next === -1 ? '' : text.slice(next))
}
