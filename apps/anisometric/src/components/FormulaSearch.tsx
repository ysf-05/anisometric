/** Accessible formula combobox. Suggestions are local text matches only. */
import { useEffect, useId, useMemo, useState } from "react";
import type { Ref } from "react";
import type { PropertyId } from "../brand";
import { suggestFormulas } from "../data/formulaCatalogue";
import { Formula } from "./ui";
import "./formula-search.css";

/** Longest formula the service accepts; one more character is kept so an
 * over-long paste is reported instead of being silently shortened. */
export const FORMULA_LIMIT = 2000;
export default function FormulaSearch({
  id,
  value,
  property,
  inputRef,
  describedBy,
  placeholder = "Enter a chemical formula",
  onChange,
  onSelect,
}: {
  id: string;
  value: string;
  property: PropertyId;
  inputRef?: Ref<HTMLInputElement>;
  describedBy?: string;
  placeholder?: string;
  onChange: (value: string) => void;
  onSelect: (formula: string) => void;
}) {
  const listId = useId();
  const [focused, setFocused] = useState(false),
    [dismissed, setDismissed] = useState(false),
    [active, setActive] = useState(-1);
  const suggestions = useMemo(
    () => suggestFormulas(value, property),
    [value, property],
  );
  // A lone exact match adds nothing to what was typed.
  const useful = !(
    suggestions.length === 1 && suggestions[0].formula === value.trim()
  );
  const open = focused && !dismissed && useful && suggestions.length > 0;
  useEffect(() => {
    setActive(-1);
    setDismissed(false);
  }, [property, value]);
  useEffect(() => {
    if (open && active >= 0)
      document
        .getElementById(`${listId}-${active}`)
        ?.scrollIntoView({ block: "nearest" });
  }, [open, active, listId]);
  const choose = (formula: string) => {
    setDismissed(true);
    setActive(-1);
    onSelect(formula);
  };
  return (
    <div className="formula-combobox">
      <input
        ref={inputRef}
        id={id}
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={
          open && suggestions[active] ? `${listId}-${active}` : undefined
        }
        aria-describedby={describedBy}
        value={value}
        maxLength={FORMULA_LIMIT + 1}
        placeholder={placeholder}
        autoComplete="off"
        autoCapitalize="off"
        spellCheck={false}
        onFocus={() => {
          setFocused(true);
          setDismissed(false);
        }}
        onBlur={() => {
          setFocused(false);
          setActive(-1);
        }}
        onChange={(e) => {
          setDismissed(false);
          setActive(-1);
          onChange(e.target.value);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            if (!suggestions.length || !useful) return;
            e.preventDefault();
            if (!open || active < 0) {
              setDismissed(false);
              setActive(e.key === "ArrowDown" ? 0 : suggestions.length - 1);
              return;
            }
            const step = e.key === "ArrowDown" ? 1 : -1;
            setActive(
              (current) =>
                (current + step + suggestions.length) % suggestions.length,
            );
          } else if (e.key === "Enter") {
            if (open && suggestions[active]) {
              e.preventDefault();
              choose(suggestions[active].formula);
            } else {
              // Plain Enter submits the typed formula; close the list so it
              // never covers the result.
              setDismissed(true);
              setActive(-1);
            }
          } else if (e.key === "Escape" && open) {
            e.preventDefault();
            setDismissed(true);
            setActive(-1);
          } else if (e.key === "Tab") {
            setDismissed(true);
          }
        }}
      />
      <ul
        id={listId}
        role="listbox"
        aria-label="Formula suggestions"
        className="formula-suggestions"
        hidden={!open}
      >
        {open &&
          suggestions.map((s, i) => (
            <li
              key={s.formula}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              className={i === active ? "active" : ""}
              onMouseDown={(e) => e.preventDefault()}
              onMouseEnter={() => setActive(i)}
              onClick={() => choose(s.formula)}
            >
              <Formula value={s.formula} />
              <span>{s.name}</span>
            </li>
          ))}
        {open && (
          <li role="presentation" className="formula-suggestions-note">
            Familiar compounds · any formula can be entered
          </li>
        )}
      </ul>
      <span className="sr-only" role="status" aria-live="polite">
        {open ? `${suggestions.length} suggestions. Use arrow keys.` : ""}
      </span>
    </div>
  );
}
