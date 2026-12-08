import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright";

const baseUrl = process.env.INFRASCAN_ACCEPTANCE_URL || "http://127.0.0.1:5173";
const dockerValidationAccounts = process.env.INFRASCAN_DOCKER_VALIDATION_ACCOUNTS === "1";
const password = dockerValidationAccounts
  ? (await readFile(path.resolve(process.cwd(), "..", ".docker-validation-seed-password"), "utf8")).trim()
  : process.env.INFRASCAN_VALIDATION_TEST_PASSWORD;
const prefix = process.env.INFRASCAN_TEST_ACCOUNT_PREFIX;
const edgeExecutable = process.env.INFRASCAN_EDGE_EXECUTABLE || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
if (!password || (!dockerValidationAccounts && !prefix)) throw new Error("Set local validation credentials before running browser acceptance.");

const outputDir = path.resolve(process.cwd(), "..", "deliverables", "docker-evidence");
await mkdir(outputDir, { recursive: true });
const roles = [
  { role: "Civil Engineer", slug: "civil", dashboardHeading: "Engineering review workspace", allowed: ["/assets", "/history", "/comparison", "/analytics", "/engineering-review"], denied: ["/image-upload", "/mapping", "/maintenance", "/admin/users", "/assignments"] },
  { role: "Infrastructure Inspector", slug: "inspector", dashboardHeading: "Inspection workspace", allowed: ["/assets", "/image-upload", "/history", "/comparison", "/mapping", "/assignments", "/engineering-review"], denied: ["/maintenance", "/analytics", "/admin/users"] },
  { role: "Maintenance Engineer", slug: "maintenance", dashboardHeading: "Maintenance operations", allowed: ["/assets", "/history", "/comparison", "/maintenance"], denied: ["/image-upload", "/mapping", "/analytics", "/admin/users", "/assignments", "/engineering-review"] },
  { role: "Infrastructure Manager", slug: "manager", dashboardHeading: "Infrastructure operations overview", allowed: ["/assets", "/history", "/comparison", "/maintenance", "/analytics", "/mapping", "/assignments"], denied: ["/image-upload", "/admin/users", "/engineering-review"] },
  { role: "Administrator", slug: "admin", dashboardHeading: "Administration and platform activity", allowed: ["/assets", "/image-upload", "/history", "/comparison", "/maintenance", "/analytics", "/mapping", "/assignments", "/engineering-review", "/admin/users"], denied: [] },
];
const apiExpectations = [
  { path: "/assets", allowed: roles.map((r) => r.role) },
  { path: "/images/history", allowed: roles.map((r) => r.role) },
  { path: "/maintenance", allowed: ["Maintenance Engineer", "Infrastructure Manager", "Administrator"] },
  { path: "/analytics/damage", allowed: ["Civil Engineer", "Infrastructure Manager", "Administrator"] },
  { path: "/mapping/overview", allowed: ["Infrastructure Inspector", "Infrastructure Manager", "Administrator"] },
  { path: "/admin/users", allowed: ["Administrator"] },
  { path: "/admin/system/health", allowed: ["Administrator"] },
  { path: "/exports/inspections.csv", allowed: roles.map((r) => r.role) },
  { path: "/images/not-found/inspect", method: "POST", allowed: ["Infrastructure Inspector", "Administrator"], allowedStatus: 404 },
];
const responsiveViewports = [
  { device: "desktop", width: 1440, height: 900 },
  { device: "laptop", width: 1024, height: 768 },
  { device: "tablet", width: 768, height: 1024 },
  { device: "mobile", width: 390, height: 844 },
];
const csvHeaders = ["inspection_id", "image_id", "asset_id", "asset_name", "asset_type", "location", "inspection_date", "status", "classification", "confidence", "severity", "detection_status", "detection_count", "geometry_calibration"];

const browser = await chromium.launch({ headless: true, executablePath: edgeExecutable });
const evidence = { baseUrl, browser: "Microsoft Edge via Playwright", roles: [], generatedAt: new Date().toISOString() };
const allConsoleErrors = [];
const allFailedRequests = [];
const allFailedResponses = [];

try {
  for (const testRole of roles) {
    const context = await browser.newContext({ acceptDownloads: true });
    const page = await context.newPage();
    const consoleErrors = [];
    const failedRequests = [];
    const failedResponses = [];
    page.on("console", (message) => { if (message.type() === "error") consoleErrors.push(message.text()); });
    page.on("pageerror", (error) => consoleErrors.push(error.message));
    page.on("requestfailed", (request) => failedRequests.push({ url: request.url(), error: request.failure()?.errorText }));
    page.on("response", (response) => {
      if (response.status() >= 400) failedResponses.push({ status: response.status(), pathname: new URL(response.url()).pathname });
    });
    const username = dockerValidationAccounts
      ? `docker-${testRole.slug}@example.invalid`
      : `rbac-val-${prefix}-${testRole.slug}@example.com`;
    const loginResponse = await page.goto(`${baseUrl}/login`, { waitUntil: "domcontentloaded" });
    await page.locator("form").waitFor({ state: "visible", timeout: 15000 });
    if (testRole.slug === "civil") await page.screenshot({ path: path.join(outputDir, "login-page.png"), fullPage: true });
    await page.getByLabel("Email address").fill(username);
    await page.getByLabel("Password").fill(password);
    const loginApiResponse = page.waitForResponse((response) => response.url().includes("/auth/login"), { timeout: 15000 });
    await page.getByRole("button", { name: "Sign in" }).click();
    const authResponse = await loginApiResponse;
    if (!authResponse.ok()) {
      const loginError = (await page.locator('[role="alert"]').allTextContents()).join(" ").trim();
      const result = {
        role: testRole.role,
        loginStatus: authResponse.status(),
        loginPageStatus: loginResponse?.status() || null,
        dashboardVisible: false,
        failureStage: "login_response",
        visibleError: loginError || "Sign-in was rejected; no error text was displayed.",
        routeChecks: [],
        apiChecks: [],
        logoutReturnedToLogin: false,
        consoleErrors,
        failedRequests,
      };
      evidence.roles.push(result);
      allConsoleErrors.push(...consoleErrors.map((message) => ({ role: testRole.role, message })));
      allFailedRequests.push(...failedRequests.map((entry) => ({ role: testRole.role, ...entry })));
      allFailedResponses.push(...failedResponses.map((entry) => ({ role: testRole.role, ...entry })));
      await context.close();
      continue;
    }
    try {
      await page.waitForURL((url) => url.pathname === "/dashboard", { timeout: 15000 });
    } catch {
      const visibleError = (await page.locator('[role="alert"]').allTextContents()).join(" ").trim();
      const result = {
        role: testRole.role,
        loginStatus: authResponse.status(),
        loginPageStatus: loginResponse?.status() || null,
        dashboardVisible: false,
        failureStage: "post_login_navigation",
        currentPath: new URL(page.url()).pathname,
        visibleError: visibleError || "Login endpoint accepted the request, but the dashboard did not render.",
        routeChecks: [],
        apiChecks: [],
        logoutReturnedToLogin: false,
        consoleErrors,
        failedRequests,
      };
      evidence.roles.push(result);
      allConsoleErrors.push(...consoleErrors.map((message) => ({ role: testRole.role, message })));
      allFailedRequests.push(...failedRequests.map((entry) => ({ role: testRole.role, ...entry })));
      allFailedResponses.push(...failedResponses.map((entry) => ({ role: testRole.role, ...entry })));
      await context.close();
      continue;
    }
    await page.getByRole("heading", { name: "Welcome to InfraScan" }).waitFor({ state: "visible", timeout: 15000 });
    await page.getByRole("heading", { name: testRole.dashboardHeading }).waitFor({ state: "visible", timeout: 15000 });
    await page.screenshot({ path: path.join(outputDir, `${testRole.slug}-dashboard.png`), fullPage: true });
    const navLinks = await page.locator("nav a").allTextContents();
    const routeChecks = [];
    for (const route of [...testRole.allowed, ...testRole.denied]) {
      await page.goto(`${baseUrl}${route}`, { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(100);
      const finalPath = new URL(page.url()).pathname;
      const expectedAllowed = testRole.allowed.includes(route);
      const accessDeniedVisible = !expectedAllowed && await page.getByRole("heading", { name: "Access denied" }).isVisible().catch(() => false);
      routeChecks.push({ route, expectedAllowed, finalPath, accessDeniedVisible,
        pass: expectedAllowed ? finalPath === route : finalPath === route && accessDeniedVisible });
      if (!expectedAllowed && route === testRole.denied[0] && accessDeniedVisible) {
        await page.screenshot({ path: path.join(outputDir, `${testRole.slug}-access-denied.png`), fullPage: true });
      }
    }
    await page.goto(`${baseUrl}/dashboard`, { waitUntil: "domcontentloaded" });
    const token = await page.evaluate(() => localStorage.getItem("infrascan_token"));
    const apiChecks = [];
    for (const expectation of apiExpectations) {
      const check = await page.evaluate(async ({ token, path, method }) => {
        const response = await fetch(`/api${path}`, {
          method: method || "GET",
          headers: { Authorization: `Bearer ${token}`, ...(method === "POST" ? { "Content-Type": "application/json" } : {}) },
          ...(method === "POST" ? { body: "{}" } : {}),
        });
        return { status: response.status };
      }, { token, path: expectation.path, method: expectation.method });
      const expectedStatus = expectation.allowed.includes(testRole.role) ? (expectation.allowedStatus || 200) : 403;
      apiChecks.push({ path: expectation.path, expectedStatus, actualStatus: check.status, pass: check.status === expectedStatus });
    }

      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(`${baseUrl}/history`, { waitUntil: "domcontentloaded" });
      const csvButton = page.getByRole("button", { name: "Export CSV" });
      let csvDownload = { buttonFound: false, fileExists: false, suggestedFilename: null, bytes: 0 };
      try {
        await csvButton.waitFor({ state: "visible", timeout: 10000 });
        const downloadPromise = page.waitForEvent("download", { timeout: 15000 });
        await csvButton.click();
        const download = await downloadPromise;
        const temporaryPath = await download.path();
        const { stat } = await import("node:fs/promises");
        const fileStat = temporaryPath ? await stat(temporaryPath) : null;
        csvDownload = {
          buttonFound: true,
          suggestedFilename: download.suggestedFilename(),
          bytes: fileStat?.size || 0,
          fileExists: Boolean(fileStat?.isFile() && fileStat.size > 0),
        };
      } catch {
        csvDownload.buttonFound = await csvButton.count() > 0;
      }

      const csvCheck = await page.evaluate(async ({ token, expectedHeaders }) => {
        const parse = (text) => {
          if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
          const rows = []; let row = []; let field = ""; let quoted = false;
          for (let i = 0; i < text.length; i += 1) {
            const char = text[i];
            if (quoted) {
              if (char === '"' && text[i + 1] === '"') { field += '"'; i += 1; }
              else if (char === '"') quoted = false;
              else field += char;
            } else if (char === '"') quoted = true;
            else if (char === ",") { row.push(field); field = ""; }
            else if (char === "\n") { row.push(field.replace(/\r$/, "")); rows.push(row); row = []; field = ""; }
            else field += char;
          }
          if (quoted) throw new Error("unclosed quoted field");
          if (field.length || row.length) { row.push(field.replace(/\r$/, "")); rows.push(row); }
          return rows;
        };
        const [exportResponse, historyResponse, emptyResponse, invalidResponse, anonymousResponse] = await Promise.all([
          fetch("/api/exports/inspections.csv", { headers: { Authorization: `Bearer ${token}` } }),
          fetch("/api/images/history", { headers: { Authorization: `Bearer ${token}` } }),
          fetch(`/api/exports/inspections.csv?search_query=${encodeURIComponent(`codex-empty-${crypto.randomUUID()}`)}`, { headers: { Authorization: `Bearer ${token}` } }),
          fetch("/api/exports/inspections.csv?asset_id=0", { headers: { Authorization: `Bearer ${token}` } }),
          fetch("/api/exports/inspections.csv"),
        ]);
        const contentType = exportResponse.headers.get("content-type") || "";
        const bytes = new Uint8Array(await exportResponse.arrayBuffer());
        const bom = bytes.length >= 3 && bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf;
        const text = new TextDecoder("utf-8").decode(bytes);
        const rows = parse(text);
        const headers = rows[0] || [];
        const dataRows = rows.slice(1).filter((cells) => !(cells.length === 1 && cells[0] === ""));
        const history = historyResponse.ok ? await historyResponse.json() : [];
        const historyIds = new Set((Array.isArray(history) ? history : []).map((item) => item.id));
        const historyById = new Map((Array.isArray(history) ? history : []).map((item) => [item.id, item]));
        const exportedIds = dataRows.map((cells) => Number(cells[0]));
        const rowWidthsValid = dataRows.every((cells) => cells.length === expectedHeaders.length);
        const idsNumeric = exportedIds.every(Number.isInteger);
        const dataTypesValid = dataRows.every((cells) => Number.isInteger(Number(cells[0]))
          && Number.isInteger(Number(cells[2]))
          && (!cells[9] || (Number.isFinite(Number(cells[9])) && Number(cells[9]) >= 0 && Number(cells[9]) <= 1))
          && (!cells[12] || (Number.isInteger(Number(cells[12])) && Number(cells[12]) >= 0))
          && Number.isFinite(Date.parse(cells[6])));
        const rowsMatchHistory = historyResponse.ok && exportedIds.length === historyIds.size && exportedIds.every((id) => historyIds.has(id));
        const fieldMismatchCounts = {};
        const contentRowsMatch = rowsMatchHistory && dataRows.every((cells) => {
          const item = historyById.get(Number(cells[0]));
          const sameOptionalText = (csv, value) => csv === (value === null || value === undefined ? "" : String(value));
          const sameOptionalNumber = (csv, value) => !csv && (value === null || value === undefined)
            || Boolean(csv) && value !== null && value !== undefined
              && Number.isFinite(Number(csv)) && Number.isFinite(Number(value))
              && Math.abs(Number(csv) - Number(value)) < 1e-6;
          const csvDate = Date.parse(cells[6]);
          const recordDate = Date.parse(item.uploaded_at);
          const checks = {
            inspection_id: Number(cells[0]) === item.id,
            image_id: cells[1] === item.image_id,
            asset_id: Number(cells[2]) === item.asset_id,
            asset_name: cells[3] === item.asset_name,
            asset_type: cells[4] === item.asset_type,
            location: cells[5] === item.asset_location,
            inspection_date: Number.isFinite(csvDate) && csvDate === recordDate,
            classification: sameOptionalText(cells[8], item.classification),
            confidence: sameOptionalNumber(cells[9], item.classification_confidence),
          };
          for (const [field, matches] of Object.entries(checks)) {
            if (!matches) fieldMismatchCounts[field] = (fieldMismatchCounts[field] || 0) + 1;
          }
          return Object.values(checks).every(Boolean);
        });
        const emptyText = await emptyResponse.text();
        const emptyRows = parse(emptyText);
        return {
          httpStatus: exportResponse.status,
          nonEmpty: text.length > 0,
          utf8Bom: bom,
          contentTypeValid: contentType.toLowerCase().includes("text/csv") && contentType.toLowerCase().includes("charset=utf-8"),
          attachmentHeaderValid: (exportResponse.headers.get("content-disposition") || "").toLowerCase().includes("attachment")
            && (exportResponse.headers.get("content-disposition") || "").includes("infrascan-inspections.csv"),
          headers,
          headersValid: JSON.stringify(headers) === JSON.stringify(expectedHeaders),
          rowCount: dataRows.length,
          rowWidthsValid,
          idsNumeric,
          dataTypesValid,
          rowsMatchAuthorizedHistory: rowsMatchHistory,
          contentRowsMatchAuthorizedHistory: contentRowsMatch,
          fieldMismatchCounts,
          emptyResultStatus: emptyResponse.status,
          emptyResultHasHeadersOnly: emptyRows.length === 1 && JSON.stringify(emptyRows[0]) === JSON.stringify(expectedHeaders),
          invalidRequestStatus: invalidResponse.status,
          unauthenticatedStatus: anonymousResponse.status,
        };
      }, { token, expectedHeaders: csvHeaders });

      const responsiveChecks = [];
      for (const viewport of responsiveViewports) {
        await page.setViewportSize({ width: viewport.width, height: viewport.height });
        for (const route of testRole.allowed) {
          await page.goto(`${baseUrl}${route}`, { waitUntil: "domcontentloaded" });
          await page.locator("h1").first().waitFor({ state: "visible", timeout: 10000 }).catch(() => {});
          await page.waitForTimeout(100);
          const metrics = await page.evaluate(() => ({
            viewportWidth: window.innerWidth,
            documentWidth: document.documentElement.scrollWidth,
            bodyWidth: document.body.scrollWidth,
            horizontalOverflow: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > window.innerWidth + 1,
            headingVisible: Boolean(document.querySelector("h1")?.getBoundingClientRect().width),
            visibleNavigationLinks: [...document.querySelectorAll(".sidebar-nav a")].filter((el) => el.getBoundingClientRect().width > 0).length,
            navigationLinksBelow44px: [...document.querySelectorAll(".sidebar-nav a")].filter((el) => {
              const rect = el.getBoundingClientRect();
              return rect.width > 0 && rect.height > 0 && (rect.width < 44 || rect.height < 44);
            }).length,
            formCount: [...document.querySelectorAll("form")].filter((el) => el.getBoundingClientRect().width > 0).length,
            visibleControlCount: [...document.querySelectorAll("button, a, input:not([type=hidden]), select, textarea")].filter((el) => el.getBoundingClientRect().width > 0).length,
            actionableControlsBelow44px: [...document.querySelectorAll("button, input:not([type=hidden]), select, textarea")].filter((el) => {
              const rect = el.getBoundingClientRect();
              return rect.width > 0 && rect.height > 0 && (rect.width < 44 || rect.height < 44);
            }).length,
            tableCount: document.querySelectorAll("table").length,
            horizontallyScrollableTables: [...document.querySelectorAll(".table-scroll, .table-wrap")].filter((el) => el.scrollWidth > el.clientWidth + 1).length,
            chartCount: document.querySelectorAll("[role=img], .analytics-chart-card svg").length,
            visibleModalCount: [...document.querySelectorAll("[role=dialog], .inspection-modal")].filter((el) => el.getBoundingClientRect().width > 0).length,
          }));
          responsiveChecks.push({ device: viewport.device, width: viewport.width, route, ...metrics });
        }

        const interactionChecks = { device: viewport.device, width: viewport.width };
        if (testRole.allowed.includes("/image-upload")) {
          await page.goto(`${baseUrl}/image-upload`, { waitUntil: "domcontentloaded" });
          const assetSelect = page.locator("#asset-select");
          await assetSelect.waitFor({ state: "visible", timeout: 10000 });
          await page.waitForFunction(() => document.querySelectorAll("#asset-select option").length > 1, null, { timeout: 10000 }).catch(() => {});
          const optionCount = await assetSelect.locator("option").count();
          if (optionCount > 1) await assetSelect.selectOption({ index: 1 });
          await page.locator("#upload-file-input").setInputFiles(path.resolve(process.cwd(), "..", "datasets", "eg.jpg"));
          await page.locator(".image-preview img").waitFor({ state: "visible", timeout: 10000 });
          interactionChecks.uploadForm = {
            assetOptions: optionCount - 1,
            previewVisible: await page.locator(".image-preview img").isVisible(),
            formFitsViewport: await page.evaluate(() => document.querySelector(".upload-panel")?.getBoundingClientRect().right <= window.innerWidth + 1),
          };
          if (viewport.width === 390) await page.screenshot({ path: path.join(outputDir, `responsive-${testRole.slug}-390-upload-form.png`), fullPage: true });
        }
        if (testRole.allowed.includes("/analytics")) {
          await page.goto(`${baseUrl}/analytics`, { waitUntil: "domcontentloaded" });
          await page.locator(".analytics-chart-card").first().waitFor({ state: "visible", timeout: 10000 }).catch(() => {});
          interactionChecks.analytics = await page.evaluate(() => ({
            chartCount: document.querySelectorAll("[role=img], .analytics-chart-card svg").length,
            tableCount: document.querySelectorAll("table").length,
            horizontalOverflow: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > window.innerWidth + 1,
            chartsWithinViewport: [...document.querySelectorAll(".analytics-chart-card")].every((el) => el.getBoundingClientRect().left >= -1 && el.getBoundingClientRect().right <= window.innerWidth + 1),
            tableScrollChecks: [...document.querySelectorAll(".table-wrap")].map((el) => {
              const maxScroll = el.scrollWidth - el.clientWidth;
              const initial = el.scrollLeft;
              if (maxScroll > 1) el.scrollLeft = maxScroll;
              const works = maxScroll <= 1 || el.scrollLeft > initial;
              el.scrollLeft = initial;
              return { horizontallyScrollable: maxScroll > 1, scrollResponds: works };
            }),
          }));
          const applyFilters = page.getByRole("button", { name: "Apply filters" });
          if (await applyFilters.isVisible().catch(() => false)) {
            await applyFilters.click();
            interactionChecks.analytics.filterButtonResponsive = true;
          }
          if (viewport.width === 390) await page.screenshot({ path: path.join(outputDir, `responsive-${testRole.slug}-390-analytics.png`), fullPage: true });
        }
        if (testRole.allowed.includes("/assignments")) {
          await page.goto(`${baseUrl}/assignments`, { waitUntil: "domcontentloaded" });
          await page.locator("h1").first().waitFor({ state: "visible", timeout: 10000 }).catch(() => {});
          const selects = page.locator(".feature-filter-grid select");
          const selectCount = await selects.count();
          for (let index = 0; index < selectCount; index += 1) {
            const select = selects.nth(index);
            if (await select.locator("option").count() > 1) await select.selectOption({ index: 1 });
          }
          interactionChecks.assignmentForm = {
            selectCount,
            assignButtonVisible: await page.getByRole("button", { name: /assign asset|assign inspection|reassign inspection/i }).first().isVisible().catch(() => false),
            horizontalOverflow: await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > window.innerWidth + 1),
          };
        }
        if (testRole.slug === "admin") {
          await page.goto(`${baseUrl}/admin/users`, { waitUntil: "domcontentloaded" });
          const nameField = page.getByLabel("Name", { exact: true });
          await nameField.waitFor({ state: "visible", timeout: 10000 });
          await nameField.fill("Responsive form check");
          await page.getByLabel("Email", { exact: true }).fill("responsive-check@example.invalid");
          await page.getByLabel("Temporary password", { exact: true }).fill("test-only-placeholder-value");
          interactionChecks.adminForm = {
            requiredFieldsValid: await page.locator("form").first().evaluate((form) => form.checkValidity()),
            horizontalOverflow: await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > window.innerWidth + 1),
          };
          await nameField.fill("");
          await page.getByLabel("Email", { exact: true }).fill("");
          await page.getByLabel("Temporary password", { exact: true }).fill("");
        }
        if (testRole.allowed.includes("/engineering-review")) {
          await page.goto(`${baseUrl}/engineering-review`, { waitUntil: "domcontentloaded" });
          const reviewButton = page.getByRole("button", { name: "Review evidence" }).first();
          if (await reviewButton.count()) {
            await reviewButton.click();
            const decision = page.getByLabel("Decision", { exact: true });
            await decision.waitFor({ state: "visible", timeout: 10000 });
            await decision.selectOption({ label: "Requires Changes" });
            await page.getByLabel("Comments", { exact: true }).fill("Responsive UI check only; not submitted.");
            interactionChecks.reviewForm = {
              decisionSelectable: await decision.inputValue() !== "",
              commentsVisible: await page.getByLabel("Comments", { exact: true }).isVisible(),
              horizontalOverflow: await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > window.innerWidth + 1),
            };
          } else {
            interactionChecks.reviewForm = { available: false, reason: "No reviewable inspection was present in the queue." };
          }
        }
        await page.goto(`${baseUrl}/history`, { waitUntil: "domcontentloaded" });
        await page.waitForFunction(() => document.querySelector(".inspect-button") || document.querySelector(".feature-empty"), null, { timeout: 10000 }).catch(() => {});
        const inspectButton = page.locator(".inspect-button").first();
        if (await inspectButton.count()) {
          await inspectButton.click();
          const modal = page.locator(".inspection-modal");
          await modal.waitFor({ state: "visible", timeout: 10000 });
          interactionChecks.inspectionModal = await page.evaluate(() => {
            const modal = document.querySelector(".inspection-modal");
            const rect = modal.getBoundingClientRect();
            return {
              visible: rect.width > 0,
              withinViewportHorizontally: rect.left >= -1 && rect.right <= window.innerWidth + 1,
              internallyScrollable: modal.scrollHeight > modal.clientHeight,
              closeButtonVisible: Boolean(document.querySelector('[aria-label="Close inspection results"]')?.getBoundingClientRect().width),
            };
          });
          if (viewport.width === 390) await page.screenshot({ path: path.join(outputDir, `responsive-${testRole.slug}-390-inspection-modal.png`), fullPage: true });
          await page.getByRole("button", { name: "Close inspection results" }).click();
          interactionChecks.inspectionModal.closed = await modal.count() === 0;
        } else {
          interactionChecks.inspectionModal = { available: false, reason: "No visible inspection card in authorized history." };
        }
        (evidence.responsiveInteractionChecks ||= []).push({ role: testRole.role, ...interactionChecks });
      }
      await page.setViewportSize({ width: 1440, height: 900 });
    if (testRole.slug === "inspector") {
      const assignmentChecks = await page.evaluate(async ({ token, prefix }) => {
        const headers = { Authorization: `Bearer ${token}` };
        const [foreignAsset, foreignAnalysis, ownNotifications, ownHistory] = await Promise.all([
          fetch("/api/assets/25", { headers }),
          fetch(`/api/images/foreign-${prefix}/analysis`, { headers }),
          fetch("/api/notifications", { headers }),
          fetch("/api/images/history", { headers }),
        ]);
        const history = ownHistory.ok ? await ownHistory.json() : [];
        return {
          foreignAssetStatus: foreignAsset.status,
          foreignAnalysisStatus: foreignAnalysis.status,
          notificationsStatus: ownNotifications.status,
          historyStatus: ownHistory.status,
          foreignInspectionListed: Array.isArray(history) && history.some((row) => row.image_id === `foreign-${prefix}`),
        };
      }, { token, prefix });
      evidence.inspectorIsolation = assignmentChecks;
    }
    const signOutButton = page.getByRole("button", { name: "Sign out" });
    await signOutButton.click();
    await page.waitForURL((url) => url.pathname === "/login", { timeout: 10000 });
    const result = {
      role: testRole.role,
      loginStatus: authResponse.status(),
      loginPageStatus: loginResponse?.status() || null,
      dashboardVisible: true,
      navLinks,
      routeChecks,
      apiChecks,
      csvCheck,
      csvDownload,
      responsiveChecks,
      logoutReturnedToLogin: new URL(page.url()).pathname === "/login",
      consoleErrors,
      failedRequests,
      failedResponses,
    };
    evidence.roles.push(result);
    allConsoleErrors.push(...consoleErrors.map((message) => ({ role: testRole.role, message })));
    allFailedRequests.push(...failedRequests.map((entry) => ({ role: testRole.role, ...entry })));
      allFailedResponses.push(...failedResponses.map((entry) => ({ role: testRole.role, ...entry })));
    await context.close();
  }

  const adminResult = evidence.roles.find((result) => result.role === "Administrator");
  if (adminResult?.dashboardVisible) {
    const expiryContext = await browser.newContext();
    const expiryPage = await expiryContext.newPage();
    await expiryPage.goto(`${baseUrl}/login`, { waitUntil: "domcontentloaded" });
    await expiryPage.getByLabel("Email address").fill(dockerValidationAccounts ? "docker-admin@example.invalid" : `rbac-val-${prefix}-admin@example.com`);
    await expiryPage.getByLabel("Password").fill(password);
    await expiryPage.getByRole("button", { name: "Sign in" }).click();
    await expiryPage.waitForURL((url) => url.pathname === "/dashboard", { timeout: 15000 });
    await expiryPage.evaluate(() => localStorage.setItem("infrascan_token", "expired.invalid.token"));
    await expiryPage.reload();
    await expiryPage.waitForURL((url) => url.pathname === "/login", { timeout: 15000 });
    evidence.expiredSessionRedirectedToLogin = new URL(expiryPage.url()).pathname === "/login";
    await expiryContext.close();
  } else {
    evidence.expiredSessionRedirectedToLogin = false;
    evidence.expiredSessionCheckBlocked = "Administrator did not reach the dashboard.";
  }
} finally {
  await browser.close();
}

evidence.consoleErrors = allConsoleErrors;
evidence.failedRequests = allFailedRequests;
evidence.failedResponses = allFailedResponses;
evidence.allRoleLoginsPassed = evidence.roles.length === roles.length && evidence.roles.every((r) => r.loginStatus === 200 && r.dashboardVisible);
evidence.allRoleRouteChecksPassed = evidence.allRoleLoginsPassed && evidence.roles.every((r) => r.routeChecks.length > 0 && r.routeChecks.every((check) => check.pass));
evidence.allRoleApiChecksPassed = evidence.allRoleLoginsPassed && evidence.roles.every((r) => r.apiChecks.length === apiExpectations.length && r.apiChecks.every((check) => check.pass));
evidence.allLogoutsPassed = evidence.allRoleLoginsPassed && evidence.roles.every((r) => r.logoutReturnedToLogin);
evidence.allCsvChecksPassed = evidence.allRoleLoginsPassed && evidence.roles.every((r) => {
  const check = r.csvCheck;
  return check?.httpStatus === 200 && check.nonEmpty && check.utf8Bom && check.contentTypeValid && check.attachmentHeaderValid
    && check.headersValid && check.rowWidthsValid && check.idsNumeric && check.dataTypesValid
    && check.rowsMatchAuthorizedHistory && check.contentRowsMatchAuthorizedHistory
    && check.emptyResultStatus === 200 && check.emptyResultHasHeadersOnly
    && check.invalidRequestStatus === 422 && check.unauthenticatedStatus === 401
    && r.csvDownload?.buttonFound && r.csvDownload.fileExists && r.csvDownload.suggestedFilename === "infrascan-inspections.csv";
});
evidence.responsiveCheckCount = evidence.roles.reduce((count, role) => count + (role.responsiveChecks?.length || 0), 0);
evidence.responsiveOverflowCount = evidence.roles.reduce((count, role) => count + (role.responsiveChecks || []).filter((check) => check.horizontalOverflow).length, 0);
evidence.failedResponseCounts = Object.fromEntries([...new Set(allFailedResponses.map((entry) => entry.status))].map((status) => [status, allFailedResponses.filter((entry) => entry.status === status).length]));
evidence.consoleErrorClassification = {
  authorizationDenied: allFailedResponses.filter((entry) => entry.status === 403).length,
  missingResource: allFailedResponses.filter((entry) => entry.status === 404).length,
  unauthenticatedProbe: allFailedResponses.filter((entry) => entry.status === 401).length,
  invalidRequestProbe: allFailedResponses.filter((entry) => entry.status === 422).length,
  otherHttpErrors: allFailedResponses.filter((entry) => ![401, 403, 404, 422].includes(entry.status)).length,
  explanation: "403/404 events come from deliberate denied-route/API and nonexistent-image checks; 401 and 422 are deliberate unauthenticated and invalid-query probes."
};
evidence.failedRequestClassification = {
  expectedNavigationAbort: allFailedRequests.filter((entry) => entry.error === "net::ERR_ABORTED").length,
  other: allFailedRequests.filter((entry) => entry.error !== "net::ERR_ABORTED").length,
  explanation: "Route navigations intentionally interrupt page data requests during responsive route sweeps."
};
await writeFile(path.join(outputDir, "role-acceptance.json"), JSON.stringify(evidence, null, 2));
console.log(JSON.stringify({
  allRoleRouteChecksPassed: evidence.allRoleRouteChecksPassed,
  allRoleLoginsPassed: evidence.allRoleLoginsPassed,
  allRoleApiChecksPassed: evidence.allRoleApiChecksPassed,
  allLogoutsPassed: evidence.allLogoutsPassed,
  allCsvChecksPassed: evidence.allCsvChecksPassed,
  responsiveCheckCount: evidence.responsiveCheckCount,
  responsiveOverflowCount: evidence.responsiveOverflowCount,
  expiredSessionRedirectedToLogin: evidence.expiredSessionRedirectedToLogin,
  roleResults: evidence.roles.map(({ role, loginStatus, dashboardVisible, failureStage, currentPath, visibleError, routeChecks, apiChecks, logoutReturnedToLogin }) => ({ role, loginStatus, dashboardVisible, failureStage, currentPath, visibleError, routeFailures: routeChecks.filter((c) => !c.pass), apiFailures: apiChecks.filter((c) => !c.pass), logoutReturnedToLogin })),
  consoleErrorCount: allConsoleErrors.length,
  failedRequestCount: allFailedRequests.length,
  evidenceDir: outputDir,
}));
