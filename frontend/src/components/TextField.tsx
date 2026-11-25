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
      <input id={id} className="w-full border border-dash bg-paper px-3 py-2.5 text-base" {...inputProps} />
    </>
  )
}
