import type { ReactNode } from 'react'
import { Link } from 'react-router'

export type SidebarItem = {
  id: string
  to: string
  title: string
  meta: string
  badge?: ReactNode
}

type ListSidebarProps = {
  query: string
  onQueryChange: (query: string) => void
  searchLabel: string
  searchPlaceholder: string
  countLabel: string
  sortControl?: ReactNode
  items: SidebarItem[]
  selectedId: string | undefined
  emptyText: string
}

// An inset shadow marks the selected item, so its text does not move; the light backgrounds
// are the mock-up's .item colours, used only here, so they are not palette tokens
const ITEM_CLASSES = 'flex flex-col gap-0.5 border-b border-dashed border-dash py-2.5 pr-2.5 pl-[13px]'
const SELECTED_ITEM_CLASSES = 'bg-[#fff7f1] shadow-[inset_3px_0_var(--color-orange)]'
const IDLE_ITEM_CLASSES = 'hover:bg-[#f5f6fb]'

// Left column of the CV and job offer screens (.side in the mock-up)
export function ListSidebar({
  query,
  onQueryChange,
  searchLabel,
  searchPlaceholder,
  countLabel,
  sortControl,
  items,
  selectedId,
  emptyText,
}: ListSidebarProps) {
  return (
    <aside className="sticky top-3 border-t-3 border-navy pt-3 max-[760px]:static">
      <input
        type="search"
        aria-label={searchLabel}
        autoComplete="off"
        placeholder={searchPlaceholder}
        value={query}
        onChange={(event) => onQueryChange(event.target.value)}
        className="w-full border border-dash bg-paper px-3 py-2.5 text-base"
      />
      <div className="my-2 flex items-center justify-between gap-2">
        <span className="text-[13px] text-navy-muted">{countLabel}</span>
        {sortControl}
      </div>
      <div className="max-h-[560px] overflow-y-auto border-t border-dash max-[760px]:max-h-[260px]">
        {items.length === 0 && <p className="my-[1em] text-[13px] text-navy-muted">{emptyText}</p>}
        {items.map((item) => {
          const isSelected = item.id === selectedId
          return (
            <Link
              key={item.id}
              to={item.to}
              aria-current={isSelected ? 'page' : undefined}
              className={`${ITEM_CLASSES} ${isSelected ? SELECTED_ITEM_CLASSES : IDLE_ITEM_CLASSES}`}
            >
              <span className="flex items-baseline justify-between gap-2">
                <b>{item.title}</b>
                {item.badge}
              </span>
              <span className="text-[13px] text-navy-muted">{item.meta}</span>
            </Link>
          )
        })}
      </div>
    </aside>
  )
}
