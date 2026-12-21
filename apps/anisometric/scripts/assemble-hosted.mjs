import { createHash } from "node:crypto";
import { cpSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
const site = "dist-hosted";
cpSync("dist-research", site + "/research", { recursive: true });
const research = site + "/research/index.html";
// Keep the independently downloadable Research edition offline. Only the
// hosted copy permits Cloudflare's injected script and metrics endpoint.
const beacon =
  "script-src 'self' https://static.cloudflareinsights.com/beacon.min.js https://static.cloudflareinsights.com/beacon.min.js/;";
const endpoint = "https://cloudflareinsights.com/cdn-cgi/rum";
const html = readFileSync(research, "utf8");
if (!html.includes("connect-src 'none';"))
  throw Error(
    "Review the standalone Research network policy before publishing.",
  );
writeFileSync(
  research,
  html
    .replace("connect-src 'none';", `${beacon} connect-src ${endpoint};`)
    .replace(
      "<body>",
      '<body><a href="/" style="display:block;text-align:center;padding:12px;font-size:14px">← Open Anisometric</a>',
    ),
);
writeFileSync(
  site + "/_routes.json",
  JSON.stringify({ version: 1, include: ["/api/*"], exclude: [] }),
);
writeFileSync(
  site + "/_headers",
  `/*
  Content-Security-Policy: default-src 'self'; ${beacon} connect-src 'self' ${endpoint}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'
  Referrer-Policy: same-origin
  X-Content-Type-Options: nosniff
  Permissions-Policy: camera=(), microphone=(), geolocation=()
`,
);
const documents = JSON.parse(
  readFileSync("../../results/publication/documents_receipt.json", "utf8"),
).documents;
documents["BandGapAtlas_Research_Paper.pdf"] = {
  sha256: "10f1bbfb02694125e140b89a380a29261ed6e5dc91da19bcc7cdb96fd19ecdb5",
};
for (const item of readdirSync(site, {
  recursive: true,
  withFileTypes: true,
})) {
  if (item.isDirectory()) continue;
  const path = item.parentPath + "/" + item.name;
  if (
    item.isFile() &&
    item.parentPath === site + "/assets" &&
    item.name.endsWith(".pdf")
  ) {
    const name = item.name.replace(/-[\w-]+\.pdf$/, ".pdf");
    if (
      createHash("sha256").update(readFileSync(path)).digest("hex") !==
      documents[name]?.sha256
    )
      throw Error("Unreviewed document " + path);
    continue;
  }
  if (
    !item.isFile() ||
    !/^dist-hosted\/(?:_routes\.json|_headers|anisometric-mineral\.jpg|THREE-LICENSE\.txt|structures\/(?:README\.md|cod\/(?:1526507|2300450|5000223|9008845|9009083)\.cif)|(?:research\/)?(?:index\.html|SOFTWARE_NOTICES\.txt|FONT_LICENSES\.txt|fonts\/(?:NEWSREADER-LICENSE\.txt|newsreader-latin-wght-normal\.woff2)|assets\/[\w-]+-[\w-]+\.(?:js|css|webp|woff2)))$/.test(
      path,
    )
  )
    throw Error(path);
  if (
    /\.(js|html|css)$/.test(path) &&
    /127\.0\.0\.1|localhost|\/Users\/|MODAL_SECRET|MODAL_KEY|fixture_mode|not_scientific_evidence|synthetic-interface|\.npz\b|application_reference\.json/.test(
      readFileSync(path, "utf8"),
    )
  )
    throw Error("Unexpected private or local reference in " + path);
}
writeFileSync(
  site + "/SOFTWARE_NOTICES.txt",
  readFileSync(site + "/research/SOFTWARE_NOTICES.txt", "utf8") +
    "\n@cfworker/json-schema\n" +
    readFileSync("hosted/SCHEMA-LICENSE.txt", "utf8"),
);
