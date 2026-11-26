import { useId, type TextareaHTMLAttributes } from 'react'

type TextAreaFieldProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string
  // Under the "Paste text" tab the tab itself names the field, as in the mock-up
  labelHidden?: boolean
}

export function TextAreaField({ label, labelHidden = false, ...textareaProps }: TextAreaFieldProps) {
  const id = useId()
  return (
    <>
      <label htmlFor={id} className={labelHidden ? 'sr-only' : 'mt-3.5 mb-1.5 block text-[14px] font-bold'}>
        {label}
      </label>
      <textarea
        id={id}
        autoComplete="off"
        className="block min-h-[180px] w-full resize-y border border-dash bg-paper px-3 py-2.5 text-[15px]"
        {...textareaProps}
      />
    </>
  )
}
