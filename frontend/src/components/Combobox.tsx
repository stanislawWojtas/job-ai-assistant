import { useId, useState, type KeyboardEvent } from 'react'

export type ComboboxOption = {
  id: string
  title: string
  meta: string
  // Text the typed query is looked up in, e.g. the title and the company of an offer
  searchText: string
}

// As in the mock-up: the field finds one item, so a few matches are enough
const MAX_OPTIONS = 6

type ComboboxProps = {
  label: string
  placeholder: string
  options: ComboboxOption[]
  selectedId: string | null
  onSelect: (id: string | null) => void
}

// Searchable field (.combo in docs/design/screens-mock.html), following the WAI-ARIA combobox pattern
// with aria-activedescendant: the focus stays in the input while the arrows move through the list
export function Combobox({ label, placeholder, options, selectedId, onSelect }: ComboboxProps) {
  const id = useId()
  const listId = `${id}-list`
  // Initialized once: the page mounts the field only after its options have loaded
  const [text, setText] = useState(() => options.find((option) => option.id === selectedId)?.title ?? '')
  const [open, setOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(0)

  // With an item chosen the text is its title, which would match only that item, so the list is not filtered
  const lowerText = text.trim().toLowerCase()
  const matching =
    selectedId === null ? options.filter((option) => option.searchText.toLowerCase().includes(lowerText)) : options
  const visible = matching.slice(0, MAX_OPTIONS)
  const active = open ? visible[activeIndex] : undefined
  const optionId = (index: number) => `${id}-option-${index}`

  function openList() {
    setOpen(true)
    setActiveIndex(0)
  }

  function choose(option: ComboboxOption) {
    setText(option.title)
    setOpen(false)
    onSelect(option.id)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      if (open) {
        setActiveIndex(Math.min(activeIndex + 1, Math.max(visible.length - 1, 0)))
      } else {
        openList()
      }
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex(Math.max(activeIndex - 1, 0))
    } else if (event.key === 'Enter' && active !== undefined) {
      event.preventDefault()
      choose(active)
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-[14px] font-bold">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={active === undefined ? undefined : optionId(activeIndex)}
          autoComplete="off"
          placeholder={placeholder}
          value={text}
          onClick={openList}
          onChange={(event) => {
            setText(event.target.value)
            openList()
            // Typing over a chosen item means looking for another one
            if (selectedId !== null) onSelect(null)
          }}
          onKeyDown={handleKeyDown}
          // Covers Tab and a click anywhere outside; a click on an option keeps the focus (see onMouseDown)
          onBlur={() => setOpen(false)}
          className="w-full border border-dash bg-paper px-3 py-2.5 text-base"
        />
        {open && (
          <div className="absolute top-full right-0 left-0 z-10 max-h-[300px] overflow-auto border border-navy bg-paper">
            {visible.length === 0 && <p className="px-3 py-2 text-[13px] text-navy-muted">No matches</p>}
            <ul id={listId} role="listbox" aria-label={label}>
              {visible.map((option, index) => (
                <li
                  key={option.id}
                  id={optionId(index)}
                  role="option"
                  aria-selected={index === activeIndex}
                  // Without this the input would lose the focus and close the list before the click lands
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => choose(option)}
                  onMouseEnter={() => setActiveIndex(index)}
                  className={`flex cursor-pointer flex-col border-b border-dashed border-dash px-3 py-2 ${index === activeIndex ? 'bg-[#fff7f1]' : ''}`}
                >
                  <b>{option.title}</b>
                  <span className="text-[13px] text-navy-muted">{option.meta}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}
