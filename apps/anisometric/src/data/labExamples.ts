/** Public, illustrative reading values only. Never sent to the model or used to score the study. */
export type LabReference = {
  formula: string;
  value: number;
  source: string;
  url: string;
};
const ioffe = (formula: string, value: number, phase = "") => ({
  formula,
  value,
  source: `Ioffe · 300 K${phase}`,
  url: `https://www.ioffe.ru/SVA/NSM/Semicond/${formula}/bandstr.html`,
});
const kittel = (formula: string, value: number) => ({
  formula,
  value,
  source: "Kittel · 8th ed., p. 262, table 2 · sample conditions unspecified",
  url: "https://books.google.com/books?vid=ISBN9780471415268",
});
export const bandGapExamples = [
  ioffe("GaAs", 1.424),
  {
    formula: "ZnO",
    value: 3.37,
    source: "ZnO review · room temperature, direct gap",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC5453364/",
  },
  ioffe("Si", 1.12),
  {
    formula: "CdTe",
    value: 1.5,
    source: "NREL · thin-film photovoltaics, approximate",
    url: "https://docs.nlr.gov/docs/fy06osti/38954.pdf#page=3",
  },
  ioffe("GaN", 3.39, " · wurtzite"),
  {
    formula: "MgO",
    value: 7.8,
    source: "Bulk MgO · optical, approximate",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC10481257/",
  },
];
export const temperatureExamples = [
  kittel("MgB2", 39),
  kittel("YBa2Cu3O6.9", 90),
  kittel("Nb3Sn", 18.05),
  kittel("NbN", 16),
  kittel("V3Si", 17.1),
  kittel("Nb3Al", 17.5),
];
export function exampleText(examples: LabReference[]) {
  // A bare formula opts into a published reference. An explicit number is
  // always a measurement supplied by the user, even if it happens to match.
  return examples.map(({ formula }) => formula).join("\n");
}
export function parseInputs(text: string, examples: LabReference[]) {
  return text
    .split(/\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [formula, raw, ...extra] = line
        .split(/[,\t;]/)
        .map((v) => v.trim());
      const known = examples.find((e) => e.formula === formula);
      const supplied = !!raw;
      const value = supplied ? Number(raw) : (known?.value ?? null);
      if (
        extra.length ||
        (supplied && !/^\+?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(raw)) ||
        (value !== null && (!Number.isFinite(value) || value < 0))
      )
        return {
          formula,
          reference: null,
          referenceError: "Use one nonnegative reference value.",
          citation: undefined,
        };
      return {
        formula,
        reference: value,
        referenceError: "",
        citation: supplied ? undefined : known,
      };
    });
}
