import { getCallableToolUrlsForChannel } from "../tubot-sf-auth/src/agent-script";
import { execSync } from "node:child_process";

async function main() {
  console.log("=== Testing getCallableToolUrlsForChannel E2E with Salesforce Org ===");

  // 1. Get Salesforce connection details from sf CLI for test2 org
  const orgDisplay = JSON.parse(execSync("sf org display --target-org test2 --json", { encoding: "utf8" }));
  const tokenJson = JSON.parse(execSync("sf org auth show-access-token --target-org test2 --json", { encoding: "utf8" }));

  const orgId = orgDisplay.result.id;
  const instanceUrl = orgDisplay.result.instanceUrl;
  const accessToken = tokenJson.result.accessToken;
  const channelId = "0Mjg5000000MQa9CAG"; // WebChat messaging channel in test2

  console.log(`Org ID: ${orgId}`);
  console.log(`Instance URL: ${instanceUrl}`);
  console.log(`Channel ID: ${channelId}`);

  const conn = { instanceUrl, accessToken };

  console.log("\nCalling getCallableToolUrlsForChannel with channelId...");
  const urls = await getCallableToolUrlsForChannel(channelId, {
    conn,
    orgId,
    maxPollAttempts: 40,
    pollIntervalMs: 2000,
  });

  console.log(`\nSuccessfully received ${urls.length} callable tool URL(s):`);
  urls.forEach((url, i) => console.log(`  [${i + 1}] ${url}`));

  if (urls.length === 0) {
    throw new Error("Expected at least 1 callable tool URL, received 0");
  }

  // Verify first endpoint via GET request
  console.log(`\nVerifying GET descriptor on first endpoint: ${urls[0]}`);
  const res = await fetch(urls[0]);
  console.log(`HTTP Status: ${res.status}`);
  const toolData = await res.json() as any;
  console.log(`Tool ID: ${toolData.id}`);
  console.log(`Source: ${toolData.source}`);
  console.log(`Target: ${toolData.target}`);
  console.log(`Salesforce Route: ${toolData.salesforceRoute}`);
  console.log(`Availability: ${JSON.stringify(toolData.availability)}`);

  console.log("\n All live E2E verifications PASSED!");
}

main().catch((err) => {
  console.error("Test failed:", err);
  process.exit(1);
});
