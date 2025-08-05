import asyncio
from .bot import ScraperBot
from .logger import setup_logger
from .bot_config import PERFORMANCE

# Set up logger
logger = setup_logger("ScraperBotMain")

# Get interval from config or default to 300 seconds (5 minutes)
SCRAPE_INTERVAL = PERFORMANCE.get("SCRAPE_INTERVAL", 300)


async def main():
    bot = ScraperBot()
    logger.info(f"Starting ScraperBot continuous mode. Scrape interval: {SCRAPE_INTERVAL} seconds.")
    while True:
        try:
            logger.info("Starting new scrape/upload cycle.")
            result = await bot.run()
            logger.info(f"Cycle complete. Result: {result}")
        except Exception as e:
            logger.exception(f"Error during bot cycle: {e}")
        logger.info(f"Sleeping for {SCRAPE_INTERVAL} seconds before next cycle.")
        await asyncio.sleep(SCRAPE_INTERVAL)


if __name__ == "__main__":
    asyncio.run(main())