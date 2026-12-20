import { execFileSync } from "node:child_process";
import { readdirSync } from "node:fs";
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
check();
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
