import type { ReactNode } from 'react'

type PageHeaderProps = {
  title: string
  description?: string
  actions?: ReactNode
}

export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <div className="mb-4.5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-[30px] leading-[1.1] font-bold tracking-[-0.02em]">{title}</h1>
        {description && <p className="text-[14px] text-navy-muted">{description}</p>}
      </div>
      {actions}
    </div>
  )
}
