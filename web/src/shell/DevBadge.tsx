import styles from './DevBadge.module.css'
import { isDevBuild, useHealth } from './useHealth'

/** A "DEV" badge beside the name when a development build is serving this page. */
export function DevBadge() {
  const health = useHealth()
  if (!health.data || !isDevBuild(health.data.version)) return null
  return (
    <span className={styles.badge} title={`Development build ${health.data.version}`}>
      DEV
    </span>
  )
}
