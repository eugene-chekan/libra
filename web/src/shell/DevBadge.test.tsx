import { QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { FakeLibraApi } from '../api/FakeLibraApi'
import { createQueryClient } from '../queryClient'
import { DevBadge } from './DevBadge'
import { isDevBuild } from './useHealth'

function renderBadge(version: string) {
  render(
    <ApiProvider api={new FakeLibraApi({ health: { status: 'ok', version } })}>
      <QueryClientProvider client={createQueryClient()}>
        <DevBadge />
      </QueryClientProvider>
    </ApiProvider>
  )
}

describe('DevBadge', () => {
  it('marks a development build', async () => {
    renderBadge('0.3.0.dev0')

    expect(await screen.findByText('DEV')).toHaveAttribute('title', 'Development build 0.3.0.dev0')
  })

  it('stays away on a release', async () => {
    renderBadge('0.2.7')
    await act(async () => {})

    expect(screen.queryByText('DEV')).not.toBeInTheDocument()
  })
})

describe('isDevBuild', () => {
  it('knows a development or pre-release version from a release', () => {
    expect(['0.3.0.dev0', '0.3.0.dev', '0.3.0rc1', '0.3.0a2', '0.3.0b1'].map(isDevBuild)).toEqual([
      true,
      true,
      true,
      true,
      true,
    ])
    expect(['0.2.7', '1.0.0', '0.2.10'].map(isDevBuild)).toEqual([false, false, false])
  })
})
