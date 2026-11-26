import type { ButtonHTMLAttributes } from 'react'
import { Link, type LinkProps } from 'react-router'

type ButtonVariant = 'primary' | 'secondary' | 'quiet'

const BASE_CLASSES = 'inline-block min-h-[42px] cursor-pointer border px-4 py-2.5 text-[14px] font-bold'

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
  return <button className={`${BASE_CLASSES} disabled:opacity-50 ${VARIANT_CLASSES[variant]}`} {...props} />
}

type ButtonLinkProps = LinkProps & {
  variant?: ButtonVariant
}

// A button that only navigates stays a link, like the mock-up's <a class="btn">
export function ButtonLink({ variant = 'secondary', ...props }: ButtonLinkProps) {
  return <Link className={`${BASE_CLASSES} ${VARIANT_CLASSES[variant]}`} {...props} />
}
