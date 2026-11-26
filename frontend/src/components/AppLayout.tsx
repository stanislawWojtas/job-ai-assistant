import { Link, Navigate, NavLink, Outlet, useMatch } from 'react-router'

import { useAuth } from '../auth/useAuth'
import { useConfirm } from '../confirm/useConfirm'

const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/cvs', label: 'My CVs' },
  { to: '/jobs', label: 'Job offers' },
  { to: '/analyses', label: 'Analyses' },
  { to: '/skills', label: 'Skill profile' },
]

// Shared by the nav bar content and <main>, so the logo and the page content start on the same line;
// centered on wide screens
const CONTENT_COLUMN_CLASSES = 'mx-auto max-w-[1100px] px-[clamp(16px,3vw,32px)]'

const NAV_LINK_CLASSES = 'text-[14px] font-medium'
// An inset shadow, as in the mock-up: a bottom border would make the active link 2px taller
const ACTIVE_NAV_LINK_CLASSES =
  'text-[14px] font-bold text-orange-light shadow-[inset_0_-2px_0_var(--color-orange-light)]'

export function AppLayout() {
  const { isAuthenticated, logout } = useAuth()
  const confirm = useConfirm()
  // Grid paper only on the analysis result (docs/design/style-guide.md); every other screen stays plain white
  const isAnalysisResult = useMatch('/analyses/:id') !== null

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  async function handleLogout() {
    const confirmed = await confirm({
      title: 'Log out?',
      message: 'Unsaved changes on this page will be lost.',
      confirmLabel: 'Log out',
    })
    if (confirmed) {
      await logout()
    }
  }

  return (
    // min-h-svh lets the grid reach the bottom of the window on short pages
    <div className={`min-h-svh ${isAnalysisResult ? 'grid-paper' : ''}`}>
      {/* The bar's background spans the window; its content lines up with the main column */}
      <nav className="border-t-4 border-orange bg-navy text-white">
        <div className={`${CONTENT_COLUMN_CLASSES} flex flex-wrap items-center gap-x-5 gap-y-1.5 py-3.5`}>
          <Link to="/" className="mr-auto text-[18px] font-bold">
            Job AI Assistant
          </Link>
          {NAV_ITEMS.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              // Without "end" the Home link would be active on every page
              end={to === '/'}
              className={({ isActive }) => (isActive ? ACTIVE_NAV_LINK_CLASSES : NAV_LINK_CLASSES)}
            >
              {label}
            </NavLink>
          ))}
          <button type="button" onClick={handleLogout} className={`cursor-pointer ${NAV_LINK_CLASSES}`}>
            Log out
          </button>
        </div>
      </nav>
      <main className={`${CONTENT_COLUMN_CLASSES} pt-6.5 pb-8`}>
        <Outlet />
      </main>
    </div>
  )
}
