import asyncio
from playwright.async_api import async_playwright
from dotenv import load_dotenv
import os

load_dotenv()

URL = os.getenv("TEE_TIME_URL", "")
USERNAME = os.getenv("TEE_TIME_USERNAME", "")
PASSWORD = os.getenv("TEE_TIME_PASSWORD", "")


async def book_tee_time():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto(URL)
        # TODO: add booking logic here
        await browser.close()


if __name__ == "__main__":
    asyncio.run(book_tee_time())
