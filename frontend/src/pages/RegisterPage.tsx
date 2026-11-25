import { useState, type SubmitEvent } from 'react'
import { Link } from 'react-router'

import { getErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { Button } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { TextField } from '../components/TextField'

export function RegisterPage() {
  const { register } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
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
    <form onSubmit={handleSubmit}>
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
      <TextField
        label="Password"
        type="password"
        autoComplete="new-password"
        required
        minLength={8}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <p className="mt-1 text-[13px] text-navy-muted">At least 8 characters.</p>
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
