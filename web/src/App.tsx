import { QueryClientProvider } from '@tanstack/react-query'
import { lazy, Suspense, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { ApiProvider } from './api/ApiProvider'
import { HttpLibraApi } from './api/HttpLibraApi'
import { HttpLibrarianService } from './librarian/HttpLibrarianService'
import { LibrarianPanel } from './librarian/LibrarianPanel'
import { LibrarianProvider } from './librarian/LibrarianProvider'
import { LibrarianServiceProvider } from './librarian/LibrarianServiceContext'
import { BookReaderProvider } from './reader/BookReaderContext'
import { EpubBookReader } from './reader/EpubBookReader'
import { ReaderScreen } from './reader/ReaderScreen'
import { createQueryClient } from './queryClient'
import { routes } from './routes'
import { AdminEventsScreen } from './screens/AdminEventsScreen'
import { AdminLayout } from './screens/AdminLayout'
import { AdminMaintenanceScreen } from './screens/AdminMaintenanceScreen'
import { AdminSettingsScreen } from './screens/AdminSettingsScreen'
import { AdminUsersScreen } from './screens/AdminUsersScreen'
import { BookScreen } from './screens/BookScreen'
import { LibraryScreen } from './screens/LibraryScreen'
import { ProfileScreen } from './screens/ProfileScreen'
import { ShelvesScreen } from './screens/ShelvesScreen'
import { LoginScreen } from './screens/LoginScreen'
import { RequireAdmin } from './session/RequireAdmin'
import { RequireSession } from './session/RequireSession'
import { SessionProvider } from './session/SessionProvider'
import { AppShell } from './shell/AppShell'
import { NotFoundScreen } from './screens/screens'
import { ErrorBoundary } from './widgets/ErrorBoundary'

// Loaded only when someone opens Help: the guide and its Markdown renderer are about an eighth of
// the client, and no other page needs them.
const HelpScreen = lazy(() => import('./help/HelpScreen').then((m) => ({ default: m.HelpScreen })))

/** The route table. */
export function AppRoutes() {
  return (
    <Routes>
      <Route path={routes.login} element={<LoginScreen />} />
      <Route element={<RequireSession />}>
        {/* Outside the shell: reading is the one screen the sidebar is in the way of. */}
        <Route path={routes.reader} element={<ReaderScreen />} />
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to={routes.library} replace />} />
          <Route path={routes.library} element={<LibraryScreen />} />
          <Route path={routes.book} element={<BookScreen />} />
          <Route path={routes.shelves} element={<ShelvesScreen />} />
          <Route path={routes.profile} element={<ProfileScreen />} />
          <Route
            path={routes.help}
            element={
              <Suspense fallback={null}>
                <HelpScreen />
              </Suspense>
            }
          />
          <Route element={<RequireAdmin />}>
            <Route element={<AdminLayout />}>
              <Route path={routes.admin} element={<Navigate to={routes.adminUsers} replace />} />
              <Route path={routes.adminUsers} element={<AdminUsersScreen />} />
              <Route path={routes.adminMaintenance} element={<AdminMaintenanceScreen />} />
              <Route path={routes.adminSettings} element={<AdminSettingsScreen />} />
              <Route path={routes.adminEvents} element={<AdminEventsScreen />} />
            </Route>
          </Route>
          <Route path="*" element={<NotFoundScreen />} />
        </Route>
      </Route>
    </Routes>
  )
}

/** Every client held in state so React creates each exactly once. */
export function App() {
  const [queryClient] = useState(createQueryClient)
  const [api] = useState(() => new HttpLibraApi())
  const [librarianService] = useState(() => new HttpLibrarianService())
  const [bookReader] = useState(() => new EpubBookReader(api))

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ApiProvider api={api}>
          <LibrarianServiceProvider service={librarianService}>
            <BrowserRouter>
              <SessionProvider>
                <LibrarianProvider>
                  <BookReaderProvider reader={bookReader}>
                    <AppRoutes />
                  </BookReaderProvider>
                  <LibrarianPanel />
                </LibrarianProvider>
              </SessionProvider>
            </BrowserRouter>
          </LibrarianServiceProvider>
        </ApiProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  )
}
