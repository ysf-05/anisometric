import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();
const head = git("rev-parse", "HEAD");
const run = (cmd, ...args) => execFileSync(cmd, args, { stdio: "inherit" });
function check() {
  if (
    git("status", "--porcelain") ||
    git(
      "ls-remote",
      "https://github.com/ysf-05/anisometric.git",
      "refs/heads/main",
    ).split(/\s/)[0] !== head ||
    git("rev-parse", "HEAD") !== head
  )
    throw Error(
      "Publish only a clean checkout matching the current GitHub main commit.",
    );
  const paths = readdirSync("functions", { recursive: true }).sort();
  if (paths.join(",") !== "api,api/[[path]].js,api/estimate.js")
    throw Error("Review changes to public routes before publishing.");
}
/** The site asks for the models named in hosted/registry.json. Stop unless the live service has them. */
async function checkService() {
  const origin = "https://anisometric.pages.dev";
  const { properties } = JSON.parse(readFileSync("hosted/registry.json"));
  for (const { property_id, model_version } of properties) {
    const response = await fetch(`${origin}/api/v1/predictions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Origin: origin },
      body: JSON.stringify({
        property_id,
        model_version,
        candidates: [{ formula: "MgB2" }],
      }),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok || body?.model_version !== model_version)
      throw Error(
        `The live service does not offer ${model_version} (${body?.error?.code ?? response.status}). Deploy deploy/worker.py first. See deploy/README.md.`,
      );
  }
}
check();
await checkService();
for (const task of [
  "test",
  "format:check",
  "build",
  "build:hosted",
  "test:research",
])
  run("npm", "run", task);
check();
run(
  "npx",
  "--yes",
  "wrangler@4.176.0",
  "pages",
  "deploy",
  "dist-hosted",
  "--project-name",
  "anisometric",
  "--branch",
  "main",
  "--commit-hash",
  head,
);
