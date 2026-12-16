import fs from "node:fs";
import path from "node:path";

const apiUrl = (process.env.SEVAAI_API_BASE_URL || "").trim().replace(/\/+$/, "");

if (!apiUrl) {
  console.log("SEVAAI_API_BASE_URL not set; keeping existing config.js.");
  process.exit(0);
}

if (!/^https?:\/\/.+/.test(apiUrl)) {
  console.error("Invalid SEVAAI_API_BASE_URL: must start with http:// or https://");
  process.exit(1);
}

const outPath = path.join(process.cwd(), "config.js");
const content = `// Generated at build time by generate-config.mjs\nconst CONFIG = {\n  API_BASE_URL: ${JSON.stringify(apiUrl)}\n};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Generated config.js with API_BASE_URL=${apiUrl}`);
