import { cpSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
const site = "dist-hosted";
cpSync("dist-research", site + "/research", { recursive: true });
const research = site + "/research/index.html";
writeFileSync(
  research,
  readFileSync(research, "utf8").replace(
    "<body>",
    '<body><a href="/" style="display:block;text-align:center;padding:12px;font-size:14px">← Predict a material</a>',
  ),
);
writeFileSync(
  site + "/_routes.json",
  JSON.stringify({ version: 1, include: ["/api/estimate"], exclude: [] }),
);
writeFileSync(
  site + "/_headers",
  `/*
  Content-Security-Policy: default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  Permissions-Policy: camera=(), microphone=(), geolocation=()
`,
);
for (const item of readdirSync(site, {
  recursive: true,
  withFileTypes: true,
})) {
  if (item.isDirectory()) continue;
  const path = item.parentPath + "/" + item.name;
  if (
    !item.isFile() ||
    !/^dist-hosted\/(?:_routes\.json|_headers|(?:research\/)?(?:index\.html|SOFTWARE_NOTICES\.txt|FONT_LICENSES\.txt|fonts\/NEWSREADER-LICENSE\.txt|assets\/(?:index-[\w-]+\.(?:js|css)|(?:crystal|opal|morning|night)-[\w-]+\.webp|(?:geist-(?:mono-)?|newsreader-)latin-wght-normal-[\w-]+\.woff2)))$/.test(
      path,
    )
  )
    throw Error(path);
  if (
    /\.(js|html|css)$/.test(path) &&
    /127\.0\.0\.1|localhost|\/Users\/|\/v1\/|canonical_id|MODAL_SECRET|training_identity|synthetic_fixture|\.cif\b/.test(
      readFileSync(path, "utf8"),
    )
  )
    throw Error("Unexpected private or local reference in " + path);
}
