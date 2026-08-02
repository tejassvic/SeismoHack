"""
Entry point for running the scraper bot continuously: python -m bot

Runs the scraping process in an infinite loop, sleeping a configurable
interval between cycles so the bot operates 24/7.
"""

import asyncio
import os

from .bot import ScraperBot
from .logger import setup_logger

# Scrape interval in seconds (configurable via SCRAPER_INTERVAL env var)
SCRAPE_INTERVAL = int(os.getenv('SCRAPER_INTERVAL', '300'))  # default 5 minutes


async def run_forever():
    """Run the scraper bot in an infinite loop."""
    bot = ScraperBot()
    logger = setup_logger('scraper_main')

    logger.info(f"Scraper bot starting. Scrape interval: {SCRAPE_INTERVAL}s")

    while True:
        try:
            await bot.run()
        except Exception as e:
            logger.error(f"Unexpected error during scrape cycle: {e}")
        finally:
            # Recreate the bot each cycle so resources (DB/session) are fresh
            bot = ScraperBot()
            logger.info(f"Sleeping for {SCRAPE_INTERVAL}s before next scrape...")
            await asyncio.sleep(SCRAPE_INTERVAL)


if __name__ == "__main__":
    asyncio.run(run_forever())