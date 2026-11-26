import { useState, type SubmitEvent } from 'react'
import { Link } from 'react-router'

import { getErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { Button } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { PasswordField } from '../components/PasswordField'
import { TextField } from '../components/TextField'

// Same limit as UserCreate in backend/app/schemas/user.py
const PASSWORD_MIN_LENGTH = 8

export function RegisterPage() {
  const { register } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  // The form has noValidate: native validation bubbles come in the browser's language, not English.
  // The email format is checked by the backend
  function validationError(): string | null {
    if (email.trim() === '') return 'Enter your email.'
    // Not trimmed: the backend counts spaces in the password length
    if (password.length < PASSWORD_MIN_LENGTH) {
      return `The password must be at least ${PASSWORD_MIN_LENGTH} characters.`
    }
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
      // Registers and logs in with the same credentials; AuthLayout then redirects to "/"
      await register(email, password)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setPending(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <h1 className="mb-1 text-[28px] font-bold">Create account</h1>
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
        autoComplete="new-password"
        required
        minLength={PASSWORD_MIN_LENGTH}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <p className="mt-1 text-[13px] text-navy-muted">At least {PASSWORD_MIN_LENGTH} characters.</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button type="submit" variant="primary" disabled={pending}>
          Register
        </Button>
      </div>
      <p className="my-[1em] text-[13px] text-navy-muted">
        Already have an account?{' '}
        <Link to="/login" className="text-orange underline">
          Log in
        </Link>
      </p>
    </form>
  )
}
