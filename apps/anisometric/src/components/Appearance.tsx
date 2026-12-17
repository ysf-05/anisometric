import type { Theme } from "../brand";
import { Icon } from "./ui";

export default function Appearance({
  theme,
  choose,
}: {
  theme: Theme;
  choose: (value: Theme) => void;
}) {
  return (
    <fieldset className="appearance">
      <legend>Appearance</legend>
      <div className="segmented">
        {(["light", "dark"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => choose(t)}
            aria-label={t === "light" ? "Light appearance" : "Dark appearance"}
            aria-pressed={theme === t}
          >
            <Icon name={t === "light" ? "sun" : "moon"} />
            <span>{t === "light" ? "Mineral Dawn" : "Optical Depth"}</span>
          </button>
        ))}
      </div>
    </fieldset>
  );
}
