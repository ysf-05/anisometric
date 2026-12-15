import assert from "node:assert/strict";

// Include collapsed detail panels and accessible chart labels. API paths,
// download filenames and machine-readable exports retain their identifiers.
export async function checkCopy(page) {
  const text = await page.evaluate(() =>
    [
      document.title,
      document.body.textContent,
      ...Array.from(
        document.querySelectorAll("[aria-label],[title],[alt],[placeholder]"),
        (node) =>
          ["aria-label", "title", "alt", "placeholder"]
            .map((key) => node.getAttribute(key))
            .join(" "),
      ),
    ].join(" "),
  );
  const match = text.match(
    /.{0,20}(?:version\s*\d+|\bv[12]\b|mile\x73tone|stage [ab]\b|\bm\d{1,2}[a-z]\b|\bE1a\b|\bU4\b|90.second tour|developer previews|serving manifest|construction freeze).{0,24}/i,
  );
  assert.equal(
    match?.[0],
    undefined,
    "Unexpected product copy at " +
      new URL(page.url()).hash +
      ": " +
      match?.[0],
  );
}
