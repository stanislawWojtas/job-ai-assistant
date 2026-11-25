import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { AuthProvider } from './auth/AuthProvider'
import { AppLayout } from './components/AppLayout'
import { AuthLayout } from './components/AuthLayout'
import { LoginPage } from './pages/LoginPage'
import { PlaceholderPage } from './pages/PlaceholderPage'
import { RegisterPage } from './pages/RegisterPage'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<AuthLayout />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>
          <Route element={<AppLayout />}>
            <Route index element={<PlaceholderPage title="Home" />} />
            <Route path="/cvs" element={<PlaceholderPage title="My CVs" />} />
            <Route path="/jobs" element={<PlaceholderPage title="Job offers" />} />
            <Route path="/analyses" element={<PlaceholderPage title="Analyses" />} />
            <Route path="/skills" element={<PlaceholderPage title="Skill profile" />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
