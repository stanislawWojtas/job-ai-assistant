import type { ReactNode } from 'react'

export function ErrorBox({ children }: { children: ReactNode }) {
  // The light orange background is the mock-up's .err colour; it is used only here, so it is not a palette token
  return (
    <div role="alert" className="mb-3 border-l-3 border-orange bg-[#fff1e8] px-3 py-2.5 text-[14px]">
      {children}
    </div>
  )
}
