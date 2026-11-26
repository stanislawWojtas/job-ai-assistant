import { useState, type SubmitEvent } from 'react'
import { Link } from 'react-router'

import { getErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { Button } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { PasswordField } from '../components/PasswordField'
import { TextField } from '../components/TextField'

export function LoginPage() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  // The form has noValidate: native validation bubbles come in the browser's language, not English
  function validationError(): string | null {
    if (email.trim() === '') return 'Enter your email.'
    // Not trimmed: spaces are valid password characters
    if (password === '') return 'Enter your password.'
    return null
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const problem = validationError()
    if (problem !== null) {
      setError(problem)
      return
    }
    setError(null)
    setPending(true)
    try {
      // On success AuthLayout redirects to "/"
      await login(email, password)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setPending(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <h1 className="mb-1 text-[28px] font-bold">Log in</h1>
      <p className="mb-3 text-[14px] text-navy-muted">Match your CV to job offers and draft cover letters.</p>
      {error && <ErrorBox>{error}</ErrorBox>}
      <TextField
        label="Email"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(event) => setEmail(event.target.value)}
      />
      <PasswordField
        label="Password"
        autoComplete="current-password"
        required
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <div className="mt-3 flex flex-wrap gap-2">
        <Button type="submit" variant="primary" disabled={pending}>
          Log in
        </Button>
      </div>
      <p className="my-[1em] text-[13px] text-navy-muted">
        No account?{' '}
        <Link to="/register" className="text-orange underline">
          Register
        </Link>
      </p>
    </form>
  )
}
