import { test, expect } from "@playwright/test";

test("wireframes stop tracking on release or interruption and recover on the next press", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const backdrop = page.locator(".backdrop");
  for (const side of ["left", "right"]) {
    const form = page.getByRole("button", {
      name: `Rotate ${side} abstract form`,
    });
    const target = form.locator(".form-hit-target");
    await expect(target).toHaveCSS("stroke", "none");
    const box = (await target.boundingBox())!;
    const x = box.x + box.width / 2,
      y = box.y + box.height / 2;
    const angle = () => form.getAttribute("data-yaw");
    await form.evaluate((el) =>
      el.addEventListener("pointerdown", (e) => {
        el.setAttribute(
          "data-test-pointer",
          String((e as PointerEvent).pointerId),
        );
      }),
    );
    for (const reason of [
      "outside",
      "lost capture",
      "window blur",
      "no buttons",
      "cancel",
      "escape",
    ]) {
      const before = await angle();
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x + 30, y + 20);
      await expect(backdrop).toHaveAttribute("data-dragging", "true");
      await expect(form).not.toHaveAttribute("data-yaw", before!);
      const pointerId = Number(await form.getAttribute("data-test-pointer"));
      if (reason === "outside") {
        await page.mouse.move(720, 180);
        await page.mouse.up();
      } else if (reason === "lost capture") {
        await form.evaluate(
          (el, id) => el.releasePointerCapture(id),
          pointerId,
        );
        await page.mouse.move(x + 40, y);
      } else if (reason === "window blur") {
        await page.evaluate(() => window.dispatchEvent(new Event("blur")));
      } else if (reason === "escape") {
        await page.keyboard.press("Escape");
      } else {
        const held = await angle();
        await form.dispatchEvent(
          reason === "cancel" ? "pointercancel" : "pointermove",
          {
            pointerId,
            pointerType: "mouse",
            isPrimary: true,
            buttons: 0,
            clientX: x + 95,
            clientY: y,
          },
        );
        expect(await angle()).toBe(held);
      }
      await expect(backdrop, reason).toHaveAttribute("data-dragging", "false");
      const stopped = await angle();
      await page.mouse.move(x - 50, y - 10);
      if (reason !== "outside") await page.mouse.up();
      await page.mouse.move(x + 80, y);
      await expect(form).toHaveAttribute("data-yaw", stopped!);
      await expect(target).toHaveCSS("stroke", "none");
    }
    await form.focus();
    await page.keyboard.press("Home");
    await expect(form).toHaveAttribute("data-yaw", "0.000");
    await page.keyboard.press("ArrowRight");
    await expect(form).toHaveAttribute("data-yaw", "0.150");
    await expect(target).toHaveCSS("stroke", "none");
    await expect(form).toHaveCSS("outline-style", "none");
    await expect(form.locator(".form-spine").first()).toHaveCSS(
      "stroke-width",
      "3px",
    );
  }
});
