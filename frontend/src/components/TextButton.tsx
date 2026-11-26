import type { ButtonHTMLAttributes } from 'react'

// .del in docs/design/screens-mock.html: a quiet action such as Delete in a table row
export function TextButton(props: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className="cursor-pointer text-[13px] text-navy-muted underline disabled:opacity-50"
      {...props}
    />
  )
}
