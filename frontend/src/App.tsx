import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { AuthProvider } from './auth/AuthProvider'
import { AppLayout } from './components/AppLayout'
import { AuthLayout } from './components/AuthLayout'
import { ConfirmProvider } from './confirm/ConfirmProvider'
import { AnalysesPage } from './pages/AnalysesPage'
import { AnalysisPage } from './pages/AnalysisPage'
import { CvFormPage } from './pages/CvFormPage'
import { CvsPage } from './pages/CvsPage'
import { HomePage } from './pages/HomePage'
import { JobFormPage } from './pages/JobFormPage'
import { JobsPage } from './pages/JobsPage'
import { LoginPage } from './pages/LoginPage'
import { RegisterPage } from './pages/RegisterPage'
import { SkillsPage } from './pages/SkillsPage'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ConfirmProvider>
          <Routes>
            <Route element={<AuthLayout />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
            </Route>
            <Route element={<AppLayout />}>
              <Route index element={<HomePage />} />
              {/* One route with an optional id keeps the list (search, sort) mounted while the selection
                  changes; the static "new" segment ranks above ":id" */}
              <Route path="/cvs/:id?" element={<CvsPage />} />
              <Route path="/cvs/new" element={<CvFormPage />} />
              <Route path="/cvs/:id/edit" element={<CvFormPage />} />
              <Route path="/jobs/:id?" element={<JobsPage />} />
              <Route path="/jobs/new" element={<JobFormPage />} />
              <Route path="/jobs/:id/edit" element={<JobFormPage />} />
              <Route path="/analyses" element={<AnalysesPage />} />
              <Route path="/analyses/:id" element={<AnalysisPage />} />
              <Route path="/skills" element={<SkillsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ConfirmProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
