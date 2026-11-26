import { createContext, useContext } from 'react'

// Separate from ConfirmProvider.tsx: react-refresh/only-export-components forbids exporting
// a hook from the same file as a component
export type ConfirmOptions = {
  title: string
  message: string
  // Label of the action button, e.g. "Delete"
  confirmLabel: string
}

// Resolves to true only when the user presses the action button
type ConfirmFunction = (options: ConfirmOptions) => Promise<boolean>

export const ConfirmContext = createContext<ConfirmFunction | null>(null)

export function useConfirm(): ConfirmFunction {
  const value = useContext(ConfirmContext)
  if (value === null) {
    throw new Error('useConfirm must be used inside ConfirmProvider')
  }
  return value
}
