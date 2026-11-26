import { Link } from 'react-router'

type NotFoundMessageProps = {
  message: string
  to: string
  linkText: string
}

export function NotFoundMessage({ message, to, linkText }: NotFoundMessageProps) {
  return (
    <div className="border-t-3 border-navy pt-3">
      <p className="text-[15px]">{message}</p>
      <Link to={to} className="mt-2 inline-block font-bold text-orange underline">
        {linkText}
      </Link>
    </div>
  )
}
