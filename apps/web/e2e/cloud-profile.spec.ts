import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir } from "node:fs/promises";

test("private cloud profile preserves palette, auth and read-only cards at five widths", async ({ page }) => {
  test.skip(process.env.OPSPROOF_E2E_CLOUD_PROFILE !== "true", "Requires owned SQL/API fixture runner");
  test.setTimeout(120_000);
  const output = process.env.OPSPROOF_E2E_CLOUD_OUTPUT!;
  await mkdir(output, { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/workloads");
  expect((await page.request.get("/api/v1/kubernetes/workloads")).status()).toBe(401);
  await page.getByLabel("Operator access key").fill(process.env.OPSPROOF_E2E_OPERATOR_KEY!);
  await page.getByRole("button", { name: "Enter workspace" }).click();
  await expect(page.getByRole("heading", { name: "Workloads", exact: true })).toBeVisible();
  const capabilities = await (await page.request.get("/api/v1/capabilities")).json();
  expect(capabilities.environment).toBe("temporary-eks");
  expect(capabilities.ai_enabled).toBe(false);
  const state = await (await page.request.get("/api/v1/kubernetes/workloads")).json();
  expect(state.recovery_enabled).toBe(false);
  expect(state.observations[0].resource.metadata.uid).toBe("isolated-ui-fixture");
  // Authenticated mutation remains denied even with the genuine session CSRF value.
  const session = await (await page.request.get("/api/v1/auth/session")).json();
  expect(session.authenticated).toBe(true);
  const denied = await page.request.post("/api/v1/kubernetes/recoveries", {
    headers: { "X-OpsProof-CSRF": session.csrf_token, "Idempotency-Key": "cloud-ui-fixture-only" },
    data: { action: "restore_demo_worker", incident_fingerprint: "fixture-incident-12345", run_id: "00000000-0000-0000-0000-000000000001" },
  });
  expect(denied.status()).toBe(403);
  expect((await denied.json()).detail).toBe("Kubernetes recovery is disabled");
  for (const width of [1440, 1280, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    for (const [route, title] of [["workloads", "Workloads"], ["deployments", "Deployments"], ["capacity", "Capacity"], ["runbooks", "Runbooks"]]) {
      await page.goto(`/${route}`);
      await expect(page.getByRole("heading", { name: title, exact: true })).toBeVisible();
      await expect(page.getByRole("heading", { name: "demo-worker", exact: true })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      const palette = await page.evaluate(() => {
        const styles = getComputedStyle(document.documentElement);
        return [styles.getPropertyValue("--forest").trim(), styles.getPropertyValue("--porcelain").trim()];
      });
      expect(palette).toEqual(["#121d19", "#f2f0e9"]);
      if (route === "runbooks") {
        await expect(page.getByRole("heading", { name: "Recovery actions are disabled" })).toBeVisible();
        await expect(page.getByLabel("Incident fingerprint")).toHaveCount(0);
        await expect(page.getByRole("button", { name: /Approve restoring/ })).toHaveCount(0);
      }
      const audit = await new AxeBuilder({ page }).analyze();
      expect(audit.violations.filter(v => ["serious", "critical"].includes(v.impact ?? ""))).toEqual([]);
      await page.screenshot({ path: `${output}/${route}-${width}.png`, fullPage: true });
    }
  }
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("dialog").getByRole("link", { name: "Capacity", exact: true }).click();
  await expect(page.getByRole("dialog")).not.toBeVisible();
  // Exercise the corrected investigation labels against the real authenticated
  // API and current production bundle. The incident ID is a synthetic empty fixture.
  await page.goto("/incidents/fixture-incident-12345/investigate");
  await expect(page.getByText("INCIDENT INVESTIGATION / Temporary EKS", { exact: true })).toBeVisible();
  await expect(page.getByText("Model evaluation is disabled.", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Evaluate model once" })).toHaveCount(0);
  for (const width of [1440, 320]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    const audit = await new AxeBuilder({ page }).analyze();
    expect(audit.violations.filter(v => ["serious", "critical"].includes(v.impact ?? ""))).toEqual([]);
    await page.screenshot({ path: `${output}/investigation-${width}.png`, fullPage: true });
  }
  expect(errors).toEqual([]);
  // This is an explicitly synthetic local observation, never AWS screenshot proof.
});

test("workspace sign out is reachable at desktop and mobile viewport heights", async ({ page }) => {
  test.skip(process.env.OPSPROOF_E2E_CLOUD_PROFILE !== "true", "Requires owned SQL/API fixture runner");
  test.setTimeout(120_000);

  for (const { width, height, scroll } of [
    { width: 1440, height: 800, scroll: false },
    { width: 1280, height: 650, scroll: true },
    { width: 768, height: 800, scroll: false },
    { width: 390, height: 700, scroll: false },
    { width: 320, height: 480, scroll: true },
  ]) {
    await test.step(`${width} x ${height}`, async () => {
      await page.setViewportSize({ width, height });
      await page.goto("/workloads");
      await page.getByLabel("Operator access key").fill(process.env.OPSPROOF_E2E_OPERATOR_KEY!);
      await page.getByRole("button", { name: "Enter workspace" }).click();
      await expect(page.getByRole("heading", { name: "Workloads", exact: true })).toBeVisible();
      const mobile = width <= 900;
      const navigation = mobile
        ? page.getByRole("dialog", { name: "Workspace navigation" })
        : page.getByRole("complementary", { name: "Workspace sidebar" });

      if (mobile) {
        const trigger = page.getByRole("button", { name: "Open navigation" });
        await trigger.click();
        await expect(navigation.getByRole("button", { name: "Close navigation" })).toBeFocused();
        await page.keyboard.press("Escape");
        await expect(navigation).not.toBeVisible();
        await expect(trigger).toBeFocused();
        await page.keyboard.press("Enter");
      }

      const signOut = navigation.getByRole("button", { name: "Sign out", exact: true });
      if (scroll) {
        await navigation.getByRole("link", { name: "Workloads", exact: true }).hover();
        await page.mouse.wheel(0, 600);
        await expect.poll(() => navigation.evaluate(element => element.scrollTop)).toBeGreaterThan(0);
      }

      await expect(signOut).toBeInViewport({ ratio: 0.99 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await signOut.press("Enter");
      await expect(page.getByRole("button", { name: "Enter workspace" })).toBeVisible();
      expect((await page.request.get("/api/v1/kubernetes/workloads")).status()).toBe(401);
      await page.reload();
      await expect(page.getByRole("button", { name: "Enter workspace" })).toBeVisible();
    });
  }
});
