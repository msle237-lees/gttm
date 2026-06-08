import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright
from dotenv import load_dotenv
import os

load_dotenv()

URL = os.getenv("TEE_TIME_URL", "")
OUTPUT_FILE = "recorded_path.json"

# Injected into every page to capture click details
CLICK_LISTENER_JS = """
window.__recordedClicks = window.__recordedClicks || [];
document.addEventListener('click', (e) => {
    const el = e.target;
    const rect = el.getBoundingClientRect();
    window.__recordedClicks.push({
        tag: el.tagName.toLowerCase(),
        id: el.id || null,
        classes: el.className || null,
        name: el.getAttribute('name') || null,
        type: el.getAttribute('type') || null,
        placeholder: el.getAttribute('placeholder') || null,
        href: el.getAttribute('href') || null,
        text: (el.innerText || el.value || '').trim().slice(0, 200),
        outerHTML: el.outerHTML.slice(0, 500),
        selector: buildSelector(el),
        url: window.location.href,
        x: Math.round(rect.left + rect.width / 2),
        y: Math.round(rect.top + rect.height / 2),
    });
}, true);

function buildSelector(el) {
    if (el.id) return '#' + CSS.escape(el.id);
    if (el.getAttribute('name')) return el.tagName.toLowerCase() + '[name="' + el.getAttribute('name') + '"]';
    if (el.getAttribute('data-testid')) return '[data-testid="' + el.getAttribute('data-testid') + '"]';
    const classes = [...el.classList].slice(0, 3).map(c => '.' + CSS.escape(c)).join('');
    return el.tagName.toLowerCase() + (classes || '');
}
"""


async def record():
    steps = []
    output = Path(OUTPUT_FILE)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        context = await browser.new_context()

        # Inject listener on every new page/navigation
        await context.add_init_script(CLICK_LISTENER_JS)

        page = await context.new_page()
        await page.goto(URL)
        print(f"Browser open. Navigate the booking flow normally, then close the browser (or press Ctrl+C).")
        print(f"Recording clicks to: {output.resolve()}\n")

        step_num = 0
        last_seen = 0

        disconnected = asyncio.Event()
        context.on("close", lambda: disconnected.set())

        while not disconnected.is_set():
            await asyncio.sleep(1)

            try:
                current_page = context.pages[-1] if context.pages else None
                if current_page is None:
                    break

                clicks = await current_page.evaluate("window.__recordedClicks || []")
                new_clicks = clicks[last_seen:]
                last_seen = len(clicks)

                for click in new_clicks:
                    step_num += 1
                    step = {"step": step_num, **click}
                    steps.append(step)
                    print(f"[{step_num}] {click['tag']} | {click['selector']} | \"{click['text'][:60]}\"")

            except KeyboardInterrupt:
                break
            except Exception:
                # page mid-navigation or closed — keep looping
                last_seen = 0

        output.write_text(json.dumps(steps, indent=2))
        print(f"\nSaved {len(steps)} steps to {output.resolve()}")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(record())
