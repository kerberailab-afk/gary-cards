import asyncio, sys
sys.path.insert(0, '/home/claude/cards')
import shoot
from playwright.async_api import async_playwright

async def main():
    srv = shoot.serve(); base = f"http://127.0.0.1:{shoot.PORT}"
    async with async_playwright() as pw:
        br = await pw.chromium.launch()
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await shoot.wire_fonts(ctx)
        pg = await ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for s in ["sheetrisk", "dealmap", "unit561"]:
            await pg.goto(f"{base}/{s}/", wait_until="networkidle")
            await pg.click("#showqr")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"shots/_qr-{s}.png")
            open_ = await pg.evaluate("document.getElementById('qrdlg').open")
            await pg.click("#qrdlg button")
            closed = await pg.evaluate("!document.getElementById('qrdlg').open")
            # share fallback: no navigator.share in headless -> clipboard/toast
            await pg.click("#share"); await pg.wait_for_timeout(300)
            toast = await pg.evaluate("document.querySelector('.toast').textContent")
            hrefs = await pg.evaluate("[...document.querySelectorAll('a')].map(a=>a.getAttribute('href'))")
            print(s, "qr open", open_, "closed", closed, "toast", repr(toast))
            print("  links:", hrefs)
        print("errors:", errs)
        await br.close()
    srv.shutdown()
asyncio.run(main())
