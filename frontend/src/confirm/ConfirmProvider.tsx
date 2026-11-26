import { useEffect, useId, useRef, useState, type ReactNode } from 'react'

import { Button } from '../components/Button'
import { ConfirmContext, type ConfirmOptions } from './useConfirm'

type ConfirmRequest = ConfirmOptions & {
  resolve: (confirmed: boolean) => void
}

// One modal confirmation window for the whole app, instead of window.confirm, whose buttons come
// in the browser's language. The native <dialog> gives the backdrop, Esc and the focus trap
export function ConfirmProvider({ children }: { children: ReactNode }) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [request, setRequest] = useState<ConfirmRequest | null>(null)
  const titleId = useId()
  const messageId = useId()

  function confirm(options: ConfirmOptions): Promise<boolean> {
    return new Promise((resolve) => setRequest({ ...options, resolve }))
  }

  useEffect(() => {
    // Opened only after the content has rendered; showModal() then focuses the first button, Cancel
    if (request !== null) {
      dialogRef.current?.showModal()
    }
  }, [request])

  // Every way out ends here: the buttons, and Esc through the close event. A second call
  // (close after a button) changes nothing, because a promise resolves only once
  function answer(confirmed: boolean) {
    request?.resolve(confirmed)
    setRequest(null)
    dialogRef.current?.close()
  }

  return (
    <ConfirmContext value={confirm}>
      {children}
      {/* m-auto: Tailwind's preflight removes the margin that centers a modal dialog */}
      <dialog
        ref={dialogRef}
        aria-labelledby={titleId}
        aria-describedby={messageId}
        onClose={() => answer(false)}
        className="m-auto w-[min(440px,calc(100%-32px))] border border-dash bg-paper p-6 text-navy backdrop:bg-navy/40"
      >
        {request !== null && (
          <>
            <h2 id={titleId} className="text-[18px] font-bold">
              {request.title}
            </h2>
            <p id={messageId} className="mt-2 text-[15px]">
              {request.message}
            </p>
            {/* Cancel comes first, so it gets the focus and Enter never confirms by accident */}
            <div className="mt-5 flex flex-wrap justify-end gap-2">
              <Button type="button" variant="quiet" onClick={() => answer(false)}>
                Cancel
              </Button>
              <Button type="button" variant="primary" onClick={() => answer(true)}>
                {request.confirmLabel}
              </Button>
            </div>
          </>
        )}
      </dialog>
    </ConfirmContext>
  )
}
