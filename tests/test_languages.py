import os

from conftest import PHONE, FakeHA
from playwright.async_api import async_playwright, expect
from test_monitor import FAIL, OK, active

from custom_components.serverpulse.runtime import Runtime


async def test_panel_language_and_public_examples(m):
    """Render only synthetic data. Keep user strings and state values unchanged."""
    rt = Runtime(m, FakeHA())
    rt.ha.receivers = [PHONE]
    names = ("Admin panel", "Website", "Shop", "Blog", "Documentation", "Cloud")
    now = 1797498000
    for i, name in enumerate((*names, "Reference A", "Reference B")):
        target = active(m, i)
        target.update(name=name, group="Demo", url=f"https://node{i}.example.org/")
        for ts in (now - 60, now):
            m.record(target, FAIL if i == 2 else OK, ts)
    m.db.execute("DELETE FROM queue")
    m.commit()

    async def command(request):
        response = await rt.action(request["action"], request["data"])
        if request["action"] == "state":
            response.update(now=now, zone="UTC", complete=True)
            for t in response["targets"]:
                t["status"] = m.status(t, now)
        return response

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL", "chrome")
        )
        page = await browser.new_page(viewport={"width": 1240, "height": 1060})
        page.set_default_timeout(4000)
        await page.expose_function("manage", command)
        await page.set_content(
            "<style>body{margin:0}</style><serverpulse-panel></serverpulse-panel>"
        )
        await page.add_script_tag(
            path="custom_components/serverpulse/frontend/panel.js", type="module"
        )
        for language, status in (("de", "Störung"), ("en", "Down")):
            await page.evaluate(
                """language => {
                document.querySelector("serverpulse-panel").hass = {
                    callWS: window.manage, locale: {language}
                };
            }""",
                language,
            )
            row = page.locator("#services .row").first
            await expect(row.locator(".badge")).to_have_text(status)
            await expect(row.locator("b")).to_have_text("Shop")
            await expect(page.locator("#references")).to_contain_text(
                "Zwei aktive Referenzen" if language == "de" else "Two active references"
            )
            await page.screenshot(path=f"build/overview-{language}.png", full_page=True)
        await expect(page.locator("h1")).to_have_text("Service monitoring")
        await expect(page.locator("#summary")).to_contain_text("Open incidents")
        await row.click()
        await expect(page.locator("#content")).to_contain_text("Timeout")
        await expect(page.locator("#content")).to_contain_text("Availability")
        await page.locator("#close").click()
        await page.set_viewport_size({"width": 360, "height": 780})
        await page.locator("#prefs").click()
        await expect(page.locator("#content")).to_contain_text("Estimated coverage")
        await expect(page.locator("#content")).to_contain_text("Oldest sample")
        assert await page.locator("#modal").evaluate(
            "el=>el.scrollWidth<=el.clientWidth"
        )
        await page.locator("#close").click()
        await page.locator("#add").click()
        await page.locator("[name=name]").fill("Wartung")
        await page.locator("[name=url]").fill("http://127.0.0.1/")
        await page.get_by_text("Save", exact=True).click()
        await expect(page.locator("#error")).to_contain_text("Only public")
        await page.locator("[name=url]").fill("https://example.net/")
        await page.get_by_text("Save", exact=True).click()
        await expect(page.locator("#services")).to_contain_text("Wartung")
        assert any(t["name"] == "Wartung" for t in m.targets.values())
        await browser.close()
