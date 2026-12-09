import { Icon, type IconName } from '../widgets/Icon'
import { Tooltip } from '../widgets/Tooltip'
import styles from './PageArrows.module.css'

interface PageArrowsProps {
  atStart: boolean
  atEnd: boolean
  onPrevious: () => void
  onNext: () => void
}

/** The two page turns, sitting either side of the text. */
export function PageArrows({ atStart, atEnd, onPrevious, onNext }: PageArrowsProps) {
  return (
    <>
      <Arrow
        label="Previous page"
        icon="chevron-left"
        side="right"
        place={styles.previous}
        disabled={atStart}
        onClick={onPrevious}
      />
      <Arrow
        label="Next page"
        icon="chevron-right"
        side="left"
        place={styles.next}
        disabled={atEnd}
        onClick={onNext}
      />
    </>
  )
}

interface ArrowProps {
  /** The button's name, and the hint shown while the pointer is over it. */
  label: string
  icon: IconName
  /** Where the hint goes: towards the text, not off the edge of the window. */
  side: 'left' | 'right'
  /** The class that puts the arrow at its edge. */
  place: string | undefined
  disabled: boolean
  onClick: () => void
}

/** One page turn, with its name as a hint beside it. */
function Arrow({ label, icon, side, place, disabled, onClick }: ArrowProps) {
  return (
    // The wrapper takes the place, so the hint is measured from the arrow itself.
    <div className={`${styles.place} ${place}`}>
      <Tooltip label={label} side={side}>
        <button
          type="button"
          className={styles.arrow}
          aria-label={label}
          disabled={disabled}
          onClick={onClick}
        >
          <Icon name={icon} size={22} />
        </button>
      </Tooltip>
    </div>
  )
}
