import fs from "node:fs";
import path from "node:path";

const apiUrl = (process.env.SEVAAI_API_BASE_URL || "").trim().replace(/\/+$/, "");
const isVercel = process.env.VERCEL === "1";
const isProd = process.env.VERCEL_ENV === "production" || process.env.NODE_ENV === "production";
const requireUrl = isVercel || isProd || process.argv.includes("--require-url");

if (!apiUrl) {
  if (requireUrl) {
    console.error(
      "Error: SEVAAI_API_BASE_URL must be set for Vercel/production builds (e.g. https://<backend>.onrender.com/api/v1)."
    );
    process.exit(1);
  }
  console.log("SEVAAI_API_BASE_URL not set in local dev; keeping existing config.js.");
  process.exit(0);
}

let parsed;
try {
  parsed = new URL(apiUrl);
} catch {
  console.error(`Invalid SEVAAI_API_BASE_URL: '${apiUrl}' is not a valid URL.`);
  process.exit(1);
}

if (!["http:", "https:"].includes(parsed.protocol)) {
  console.error("Invalid SEVAAI_API_BASE_URL: protocol must be http: or https:.");
  process.exit(1);
}

if (isProd && parsed.protocol !== "https:") {
  console.error("Invalid SEVAAI_API_BASE_URL for production: HTTPS is required.");
  process.exit(1);
}

if (isProd && ["localhost", "127.0.0.1", "0.0.0.0"].includes(parsed.hostname.toLowerCase())) {
  console.error("Invalid SEVAAI_API_BASE_URL for production: localhost/loopback URLs are not allowed.");
  process.exit(1);
}

const outPath = path.join(process.cwd(), "config.js");
const content =
  `// Generated at build time by generate-config.mjs\n` +
  `const CONFIG = {\n` +
  `  API_BASE_URL: window.SEVAAI_API_BASE_URL || ${JSON.stringify(apiUrl)}\n` +
  `};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Generated config.js with API_BASE_URL=${apiUrl}`);
