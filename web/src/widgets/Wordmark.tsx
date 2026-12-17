/** The file in `public/`, and the shape of its `viewBox`, so the image keeps its proportions. */
export const WORDMARK_SRC = '/libra-wordmark.svg'
const WORDMARK_RATIO = 92 / 79

/** The name "libra", drawn as books on a shelf. Screen readers read it as "libra". */
export function Wordmark({ height }: { height: number }) {
  return (
    <img
      src={WORDMARK_SRC}
      alt="libra"
      height={height}
      width={Math.round(height * WORDMARK_RATIO)}
      style={{ display: 'block' }}
    />
  )
}
