import { useId, useState, type InputHTMLAttributes } from 'react'

type PasswordFieldProps = Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> & {
  label: string
}

// TextField with a button that shows the password; label and input look the same as in TextField
export function PasswordField({ label, ...inputProps }: PasswordFieldProps) {
  const id = useId()
  const [visible, setVisible] = useState(false)
  return (
    <>
      <label htmlFor={id} className="mt-3.5 mb-1.5 block text-[14px] font-bold">
        {label}
      </label>
      <div className="relative">
        {/* pr-11 keeps the text clear of the button */}
        <input
          id={id}
          type={visible ? 'text' : 'password'}
          className="w-full border border-dash bg-paper py-2.5 pr-11 pl-3 text-base"
          {...inputProps}
        />
        {/* A toggle button: the label stays the same and aria-pressed says whether the password is shown.
            type="button", so Enter in the field still submits the form */}
        <button
          type="button"
          aria-label="Show password"
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
          className="absolute inset-y-0 right-0 flex w-11 cursor-pointer items-center justify-center text-navy-muted"
        >
          {/* An eye while the password is hidden, a crossed out eye while it is shown */}
          <svg
            aria-hidden
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
            <circle cx="12" cy="12" r="3" />
            {visible && <path d="M3 3l18 18" />}
          </svg>
        </button>
      </div>
    </>
  )
}
