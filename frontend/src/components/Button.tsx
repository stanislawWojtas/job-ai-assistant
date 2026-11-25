import type { ButtonHTMLAttributes } from 'react'

type ButtonVariant = 'primary' | 'secondary' | 'quiet'

// .btn.p, .btn and .btn.q from docs/design/screens-mock.html
const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary: 'border-orange bg-orange text-white',
  secondary: 'border-orange bg-paper text-orange',
  quiet: 'border-dash bg-paper text-navy',
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
}

export function Button({ variant = 'secondary', ...props }: ButtonProps) {
  return (
    <button
      className={`inline-block min-h-[42px] cursor-pointer border px-4 py-2.5 text-[14px] font-bold disabled:opacity-50 ${VARIANT_CLASSES[variant]}`}
      {...props}
    />
  )
}
