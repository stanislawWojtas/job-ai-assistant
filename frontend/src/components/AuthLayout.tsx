import { Navigate, Outlet } from 'react-router'

import { useAuth } from '../auth/useAuth'

export function AuthLayout() {
  const { isAuthenticated } = useAuth()

  // Also the redirect after a successful login or registration
  if (isAuthenticated) {
    return <Navigate to="/" replace />
  }

  return (
    <div className="grid min-h-svh place-items-center px-4 py-6">
      {/* ring-1 is the mock-up's 1px box-shadow frame, drawn outside the box like it */}
      <div className="w-[min(400px,100%)] border-t-4 border-orange bg-paper p-6 ring-1 ring-dash">
        <div className="mb-4.5 text-[15px] font-bold text-navy-muted">Job AI Assistant</div>
        <Outlet />
      </div>
    </div>
  )
}
