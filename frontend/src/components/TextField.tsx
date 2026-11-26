import { useId, type InputHTMLAttributes } from 'react'

type TextFieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string
}

export function TextField({ label, ...inputProps }: TextFieldProps) {
  const id = useId()
  return (
    <>
      <label htmlFor={id} className="mt-3.5 mb-1.5 block text-[14px] font-bold">
        {label}
      </label>
      {/* No form history suggestions by default; set before the spread, so the email and password
          fields can pass their own value for password managers */}
      <input
        id={id}
        autoComplete="off"
        className="w-full border border-dash bg-paper px-3 py-2.5 text-base"
        {...inputProps}
      />
    </>
  )
}
