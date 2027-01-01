import os
import time

from conftest import PHONE, FakeHA
from playwright.async_api import async_playwright, expect
from test_monitor import FAIL, OK

from custom_components.serverpulse.runtime import Runtime


async def test_activate_and_receive_first_result(m):
    rt = Runtime(m, FakeHA())
    rt.ha.receivers = [PHONE]
    key = next(iter(m.targets))
    actions = []

    async def command(msg):
        actions.append(msg["action"])
        return await rt.action(msg["action"], msg["data"])

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL", "chrome")
        )
        page = await browser.new_page(locale="de-DE")
        page.set_default_timeout(3000)
        await page.clock.install()
        await page.expose_function("manage", command)
        await page.set_content("<serverpulse-panel></serverpulse-panel>")
        await page.add_script_tag(
            path="custom_components/serverpulse/frontend/panel.js", type="module"
        )
        await page.evaluate("""async()=>{await customElements.whenDefined("serverpulse-panel");
          document.querySelector("serverpulse-panel").hass={callWS:window.manage}}""")
        row = page.locator("#services .row").first
        badge = row.locator(".badge")
        await expect(badge).to_have_text("Pausiert")
        await row.click()
        await page.locator("#edit").click()
        await page.locator("[name=name]").fill("Testseite")
        await page.locator("[name=enabled]").check()
        await page.get_by_text("Speichern", exact=True).click()
        await expect(page.locator("#modal")).to_be_hidden()
        await expect(row.locator("b")).to_have_text("Testseite")
        await expect(badge).to_have_text("Erste Prüfung", timeout=1500)
        assert m.targets[key]["enabled"]
        m.record(m.targets[key], OK, int(time.time()))
        await page.clock.fast_forward(1200)
        await expect(badge).to_have_text("Verfügbar", timeout=1500)
        await expect(row).to_contain_text("240 ms")
        await row.click()
        await page.locator("#toggle").click()
        await expect(badge).to_have_text("Pausiert")
        await page.locator("#summary").get_by_text("Pausiert").click()
        await row.click()
        page.once("dialog", lambda dialog: dialog.accept())
        await page.locator("#toggle").click()
        await expect(badge).to_have_text("Erste Prüfung", timeout=1500)
        await row.click()
        await expect(page.locator("#modalTitle")).to_have_text("Testseite")
        m.record(m.targets[key], FAIL, int(time.time()))
        await page.clock.fast_forward(1200)
        await expect(badge).to_have_text("Verdacht", timeout=1500)
        await expect(page.locator("#content")).to_contain_text("Zeitüberschreitung")
        await page.locator("#close").click()
        assert actions.count("toggle") == 2 and actions.count("save") == 1
        rt.ha.receivers = []
        await page.clock.fast_forward(16000)
        await expect(page.locator("#issues")).to_contain_text("Empfänger fehlt")
        assert "test" not in actions and not rt.ha.sent
        await browser.close()


async def test_status_filters(m):
    rt = Runtime(m, FakeHA())
    rt.ha.receivers = [PHONE]
    now = int(time.time())
    services = [t for t in m.targets.values() if t["kind"] != "reference"]
    for t in services[:4]:
        t.update(enabled=True, last=now)
    services[0].update(group="Lab")
    services[1].update(alarm=now)
    services[3].update(fail=1)
    services[4].update(group="Lab")
    actions = []

    def command(msg):
        actions.append(msg["action"])
        return rt.state()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL", "chrome")
        )
        page = await browser.new_page(
            viewport={"width": 1280, "height": 850}, has_touch=True
        )
        await page.clock.install()
        await page.expose_function("manage", command)
        await page.set_content(
            "<style>body{margin:0}</style><serverpulse-panel></serverpulse-panel>"
        )
        await page.add_script_tag(
            path="custom_components/serverpulse/frontend/panel.js", type="module"
        )
        await page.evaluate("""async()=>{await customElements.whenDefined("serverpulse-panel");
        document.querySelector("serverpulse-panel").hass={callWS:window.manage}}""")
        summary = page.locator("#summary")
        rows = page.locator("#services .row b")
        counts = summary.locator("b")
        await expect(counts).to_have_text(["6", "2", "1", "2"])
        await expect(rows).to_have_text(
            ["Server", "Blog", "Plesk", "Shop", "Site", "Cloud"]
        )
        services[3].update(fail=0)
        await page.clock.fast_forward(15000)
        await expect(counts).to_have_text(["6", "3", "1", "2"])
        await expect(rows).to_have_text(
            ["Server", "Plesk", "Shop", "Blog", "Site", "Cloud"]
        )
        await summary.get_by_text("Offene Vorfälle").click()
        await expect(rows).to_have_text(["Server"])
        await page.locator("#filter").select_option("Lab")
        await expect(counts).to_have_text(["2", "1", "0", "1"])
        await expect(rows).to_have_count(0)
        await expect(page.locator(".empty")).to_contain_text("Keine offenen Vorfälle")
        assert await page.locator("#incidents .notice").count() == 1
        m.data["site"] = now
        await page.clock.fast_forward(15000)
        await expect(page.locator(".empty")).to_contain_text("Vorfall am Messstandort")
        await expect(counts).to_have_text(["2", "1", "1", "1"])
        m.data["site"] = None
        available = summary.get_by_role("button", name="Verfügbar")
        await available.press("Enter")
        await expect(rows).to_have_text(["Plesk"])
        services[4].update(enabled=True, last=now)
        await page.clock.fast_forward(15000)
        await expect(rows).to_have_text(["Plesk", "Site"])
        await expect(available).to_be_focused()
        await expect(available).to_have_attribute("aria-pressed", "true")
        await page.locator("#filter").select_option("")
        await expect(rows).to_have_count(4)
        await page.set_viewport_size({"width": 360, "height": 780})
        paused = summary.get_by_role("button", name="Pausiert")
        await paused.tap()
        await expect(rows).to_have_text(["Cloud"])
        await expect(page.locator("#references .row")).to_have_count(2)
        assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        await page.screenshot(path="build/filter-mobile.png", full_page=True)
        await paused.press("Space")
        await expect(rows).to_have_count(6)
        await available.click()
        await summary.get_by_text("Dienste", exact=True).click()
        await expect(rows).to_have_count(6)
        await expect(summary.locator('[aria-pressed="true"]')).to_have_count(1)
        assert set(actions) == {"state"}
        await browser.close()


async def check_pinned_header(page):
    body = page.locator("#modalBody")
    close = page.get_by_role("button", name="Schließen")
    await expect(close).to_be_visible()
    before = await close.bounding_box()
    assert await body.evaluate("el => el.scrollTop") == 0
    await body.evaluate("el => el.scrollTop = el.scrollHeight")
    assert await body.evaluate("el => el.scrollTop") > 0
    assert await close.bounding_box() == before
    await expect(close).to_be_in_viewport(ratio=1)
    await expect(page.locator("#modalTitle")).to_be_in_viewport(ratio=1)
    await close.click()
    await expect(page.locator("#modal")).to_be_hidden()


async def test_screen(m):
    rt = Runtime(m, FakeHA())
    tablet = "mobile_app_lab_tablet"
    rt.ha.receivers = [PHONE, tablet, "mobile_app_other", "mobile_app_office"]
    target = next(iter(m.targets.values()))
    for i in range(110):
        m.sample(target, int(time.time()) - i * 60, "Erfolg", {"ms": 125})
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
        details = page.locator("#services").get_by_text("Plesk", exact=True)
        await details.click()
        await expect(page.locator(".history").last.locator(".pair")).to_have_count(100)
        await check_pinned_header(page)
        await page.set_viewport_size({"width": 360, "height": 780})
        await details.click()
        await check_pinned_header(page)
        await page.locator("#prefs").click()
        await check_pinned_header(page)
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
        selected = page.locator("input[name=receiver]:checked")
        assert await selected.input_value() == PHONE
        await page.get_by_label("LAB TABLET").check()
        await page.screenshot(path="build/recipients.png")
        await expect(page.locator("#limitChoice")).to_have_value("160")
        await expect(page.locator(".storage")).to_contain_text("Älteste Messung")
        await page.locator("#limitChoice").select_option("32")
        await page.locator("[name=remind]").fill("0")
        await page.get_by_text("Speichern", exact=True).click()
        await page.locator("#modal").wait_for(state="hidden", timeout=2500)
        assert m.settings["remind"] == 0
        assert m.settings["limit_mb"] == 32
        assert m.settings["receiver"] == [PHONE, tablet]
        assert all(t["receiver"] == [PHONE] for t in m.targets.values())
        await page.get_by_role("button", name="Einstellungen").click()
        await expect(selected).to_have_count(2)
        assert await page.locator("[name=remind]").input_value() == "0"
        await expect(page.locator("#limitChoice")).to_have_value("32")
        await page.locator("#limitChoice").select_option("custom")
        await page.locator("#limitValue").fill("75")
        await page.get_by_text("Speichern", exact=True).click()
        await page.locator("#modal").wait_for(state="hidden")
        assert m.settings["limit_mb"] == 75
        await page.locator("#add").click()
        await expect(selected).to_have_count(2)
        await page.locator("[name=name]").fill("Labortest")
        await page.locator("[name=url]").fill("http://127.0.0.1/")
        await page.get_by_text("Speichern").click()
        await page.locator("#error:not(:empty)").wait_for()
        await page.locator("[name=url]").fill("https://example.org/")
        await page.get_by_text("Speichern").click()
        await page.get_by_text("Labortest").click()
        await page.locator("#edit").click()
        await expect(selected).to_have_count(2)
        await page.get_by_label("TEST DEVICE").uncheck()
        await page.locator("[name=name]").fill("Beispiel")
        await page.get_by_text("Speichern").click()
        await page.get_by_text("Beispiel").wait_for()
        assert next(t for t in m.targets.values() if t["name"] == "Beispiel")[
            "receiver"
        ] == [tablet]
        await page.set_viewport_size({"width": 360, "height": 780})
        await page.locator("#prefs").click()
        assert await page.locator("#modal").evaluate(
            "el=>el.scrollWidth<=el.clientWidth"
        )
        await page.screenshot(path="build/recipients-mobile.png")
        await page.locator("[name=apply_all]").check()
        page.once("dialog", lambda dialog: dialog.accept())
        await page.get_by_text("Speichern", exact=True).click()
        await page.locator("#modal").wait_for(state="hidden")
        assert all(
            t["receiver"] == [PHONE, tablet]
            for t in m.targets.values()
            if t["kind"] != "reference"
        )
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
