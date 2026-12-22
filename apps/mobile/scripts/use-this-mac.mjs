// Point the iOS app at the dev servers on this Mac instead of the live site.
//
//   npm run ios:this-mac              # uses this Mac's Wi-Fi address, port 3000
//   npm run ios:this-mac -- http://192.168.1.50:3000
//   npm run ios:live                  # back to the live site in capacitor.config.json
//
// Only the generated copy (ios/App/App/capacitor.config.json, git-ignored) is
// changed, so the committed config keeps pointing at the live site.
import { execSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { networkInterfaces } from "node:os";

function wifiAddress() {
  for (const name of ["en0", "en1", ...Object.keys(networkInterfaces())]) {
    const found = (networkInterfaces()[name] ?? []).find((a) => a.family === "IPv4" && !a.internal);
    if (found) return found.address;
  }
  throw new Error("No network address found. Is this Mac on Wi-Fi?");
}

const url = process.argv[2] ?? `http://${wifiAddress()}:3000`;
execSync("npx cap sync ios", { stdio: "inherit" });

const generated = new URL("../ios/App/App/capacitor.config.json", import.meta.url);
const config = JSON.parse(readFileSync(generated, "utf8"));
config.server = { ...config.server, url, cleartext: true };
writeFileSync(generated, JSON.stringify(config, null, "\t") + "\n");

console.log(`\nThe iOS app now opens ${url}`);
console.log("Start the servers on this Mac for Wi-Fi access (docs/deployment.md), then press Run in Xcode.");
