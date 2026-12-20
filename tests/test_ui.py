import os

from conftest import PHONE, FakeHA
from playwright.async_api import async_playwright

from custom_components.serverpulse.runtime import Runtime


async def test_screen(m):
    rt = Runtime(m, FakeHA())
    rt.ha.receivers = [PHONE]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL", "chrome"), headless=True
        )
        page = await browser.new_page(
            viewport={"width": 1280, "height": 850}, locale="de-DE"
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(5000)

        async def command(msg):
            assert msg["type"] == "serverpulse/manage"
            try:
                return await rt.action(msg["action"], msg["data"])
            except ValueError as exc:
                raise RuntimeError(str(exc)) from exc

        await page.expose_function("manage", command)
        await page.set_content(
            "<style>body{margin:0}</style><serverpulse-panel></serverpulse-panel>"
        )
        await page.add_script_tag(
            path="custom_components/serverpulse/frontend/panel.js", type="module"
        )
        await page.evaluate("""async()=>{await customElements.whenDefined("serverpulse-panel");
        document.querySelector("serverpulse-panel").hass={callWS:window.manage}}""")
        await page.get_by_text("TEST DEVICE", exact=True).wait_for()
        assert await page.locator(".row").count() == 8
        await page.screenshot(path="build/desktop.png", full_page=True)
        await page.set_viewport_size({"width": 360, "height": 780})
        assert "ServerPulse" in await page.locator(".brand").inner_text()
        await page.screenshot(path="build/mobil.png", full_page=True)
        await page.set_viewport_size({"width": 1280, "height": 850})
        # HA's shadow DOM form collection has a throwing iterator.
        await page.evaluate("""() => {
          const native = Object.getOwnPropertyDescriptor(HTMLFormElement.prototype, "elements");
          Object.defineProperty(HTMLFormElement.prototype, "elements", {
            ...native, get() {
              const fields = native.get.call(this);
              Object.defineProperty(fields, Symbol.iterator, {
                configurable: true, value() { throw Error("Method not implemented."); }
              });
              return fields;
            }
          });
        }""")
        await page.get_by_role("button", name="Einstellungen").click()
        assert await page.locator("select[name=receiver]").input_value() == PHONE
        await page.locator("[name=remind]").fill("0")
        await page.get_by_text("Speichern", exact=True).click()
        await page.locator("#modal").wait_for(state="hidden", timeout=2500)
        assert m.settings["remind"] == 0
        await page.get_by_role("button", name="Einstellungen").click()
        assert await page.locator("[name=remind]").input_value() == "0"
        await page.locator("#close").click()
        await page.locator("#add").click()
        await page.locator("[name=name]").fill("Labortest")
        await page.locator("[name=url]").fill("http://127.0.0.1/")
        await page.get_by_text("Speichern").click()
        await page.locator("#error:not(:empty)").wait_for()
        await page.locator("[name=url]").fill("https://example.org/")
        await page.get_by_text("Speichern").click()
        await page.get_by_text("Labortest").click()
        await page.locator("#edit").click()
        await page.locator("[name=name]").fill("Beispiel")
        await page.get_by_text("Speichern").click()
        await page.get_by_text("Beispiel").wait_for()
        await page.set_viewport_size({"width": 360, "height": 780})
        assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        await page.locator("#services").get_by_text("Plesk", exact=True).click()
        await page.locator("#maint").wait_for()
        assert await page.locator("#modal").evaluate(
            "el=>el.scrollWidth<=el.clientWidth"
        )
        await page.locator("#maint").click()
        await page.locator("[name=start]").fill("2099-01-01T10:00")
        await page.locator("[name=end]").fill("2099-01-01T11:00")
        await page.get_by_text("Speichern", exact=True).click()
        await page.locator("#modal").wait_for(state="hidden")
        assert next(t for t in m.targets.values() if t["name"] == "Plesk")[
            "maintenance"
        ]
        assert not any(t["enabled"] for t in m.targets.values())
        assert not errors and not rt.ha.sent
        await browser.close()
