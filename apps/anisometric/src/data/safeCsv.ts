export function safeCsv(value: unknown): string {
  const text = String(value ?? "");
  const safe =
    /^[\t\r\n]/.test(text) || /^[\s]*[=+@-]/.test(text) ? `'${text}` : text;
  return `"${safe.replaceAll('"', '""')}"`;
}
