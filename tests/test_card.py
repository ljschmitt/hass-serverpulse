import os

from playwright.async_api import async_playwright


async def test_card():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL", "chrome"), headless=True
        )
        page = await browser.new_page(
            viewport={"width": 410, "height": 420}, locale="de-DE"
        )
        await page.set_content(
            """<style>body{background:#edf1f4;font:15px Segoe UI;padding:10px;color:#163245}</style><serverpulse-card></serverpulse-card>"""
        )
        await page.add_script_tag(
            path="custom_components/serverpulse/frontend/card.js", type="module"
        )
        await page.evaluate("""async()=>{
          await customElements.whenDefined("serverpulse-card");
          const card=document.querySelector("serverpulse-card");
          card.setConfig({});
          card.addEventListener("hass-more-info",e=>window.opened=e.detail.entityId);
          const row=(name,state,ms,reason,profile="web")=>({
            entity_id:"sensor.test_"+name,state,attributes:{target_name:name,monitor_target:name,profile,response_ms:ms,reason,incident_since:reason?1797772320:null,last_check:1797772440}
          });
          card.hass={config:{time_zone:"Europe/Berlin"},states:{
            home:row("Website","Verfügbar",108,""),
            cloud:row("Nextcloud","Verfügbar",241,""),
            panel:row("Plesk","Störung",null,"Zeitüberschreitung"),
            ref:row("Referenz","Verfügbar",44,"","reference")
          }};
        }""")
        assert await page.locator("h2").inner_text() == "ServerPulse"
        assert await page.get_by_role("button").count() == 3
        assert await page.locator("strong").first.inner_text() == "Plesk"
        await page.get_by_role("button").first.click()
        assert await page.evaluate("window.opened") == "sensor.test_Plesk"
        await page.screenshot(path="build/card.png")
        await page.evaluate("""() => {
          const card = document.querySelector("serverpulse-card");
          card.hass = {...card._hass, locale: {language: "en"}};
        }""")
        assert "2 / 3 available" in await page.locator("header").inner_text()
        assert "Timeout" in await page.get_by_role("button").first.inner_text()
        assert "Down" in await page.locator("b").first.inner_text()
        await browser.close()
