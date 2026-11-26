import type { ButtonHTMLAttributes } from 'react'

type ChipVariant = 'default' | 'open' | 'selected'

// .chip, .chip.open and .chip.sel from docs/design/screens-mock.html
const VARIANT_CLASSES: Record<ChipVariant, string> = {
  default: 'border-navy bg-paper',
  open: 'border-navy bg-navy text-white',
  selected: 'border-orange bg-paper font-bold text-orange',
}

type ChipProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ChipVariant
}

export function Chip({ variant = 'default', ...props }: ChipProps) {
  return (
    <button
      type="button"
      className={`inline-flex cursor-pointer items-baseline gap-2 border px-2.5 py-1.5 text-[14px] ${VARIANT_CLASSES[variant]}`}
      {...props}
    />
  )
}
