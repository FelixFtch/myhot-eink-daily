import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { test } from "node:test";

const ROOT = resolve(import.meta.dirname, "..");

test("reterminal-gen.py --demo renders offline 800x480 HTML, WOFF2 subsets, QR codes and RSS feeds", () => {
  const out = mkdtempSync(join(tmpdir(), "myhot-eink-test-"));
  try {
    execFileSync("python3", [join(ROOT, "reterminal-gen.py"), "--demo", "--no-png", "--out", out], {
      cwd: ROOT,
      stdio: "pipe",
    });

    for (const f of ["p1.html", "p2.html", "p3.html", "p4.html", "p1.xml", "p2.xml", "p3.xml", "p4.xml", "proj-1.html", "proj-5.html", "index.html"]) {
      assert.ok(existsSync(join(out, f)), `expected ${f} to be generated`);
    }

    const p4 = readFileSync(join(out, "p4.html"), "utf8");
    assert.ok(p4.includes("MyHOT 最新动态"), "p4 should use neutral MyHOT heading");
    assert.ok(!p4.includes("AIHOT 最新"), "p4 must not use upstream AIHOT trademark in heading");
    assert.ok(p4.includes("data:font/woff2;base64,"), "embedded subsetted woff2 font expected");

    const proj1 = readFileSync(join(out, "proj-1.html"), "utf8");
    assert.ok(proj1.includes("vllm-project/vllm"), "demo featured repository expected");
    assert.ok(proj1.includes("<svg"), "inline SVG QR code expected");
    assert.ok(proj1.includes("94"), "numeric AI score expected");
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("scripts/init-env.ts --local-gpu configures standard Ollama port 11434 and rsshub allowlist", () => {
  const dir = mkdtempSync(join(tmpdir(), "myhot-init-env-"));
  try {
    copyFileSync(join(ROOT, ".env.example"), join(dir, ".env.example"));
    execFileSync(process.execPath, [join(ROOT, "scripts/init-env.ts"), "--local-gpu"], {
      cwd: dir,
      stdio: "pipe",
    });
    const envPath = join(dir, ".env");
    const envText = readFileSync(envPath, "utf8");
    assert.match(envText, /^LLM_BASE_URL=http:\/\/host\.docker\.internal:11434\/v1$/m);
    assert.match(envText, /^LLM_API_KEY=ollama$/m);
    assert.match(envText, /^PRIVATE_FEED_HOSTS=rsshub$/m);
    assert.match(envText, /^ADMIN_PASSWORD=\S{12,}$/m);
    assert.equal(statSync(envPath).mode & 0o777, 0o600);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
