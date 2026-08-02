"""
Main Scraper Bot

Orchestrates the entire earthquake data scraping process by coordinating
the scraper, processor, and database modules using async operations.
"""

import asyncio

from .scraper import EarthquakeScraper
from .processor import DataProcessor
from .database import DatabaseManager
from .logger import setup_logger
from .ml_model import predict_single


class ScraperBot:
    """
    Main bot class that orchestrates earthquake data scraping and storage
    using async operations.
    """

    def __init__(self, db_config=None, scraper_config=None):
        """
        Initialize the scraper bot.

        Args:
            db_config (dict): Database configuration
            scraper_config (dict): Scraper configuration
        """
        self.logger = setup_logger('scraper_bot')
        self.scraper = EarthquakeScraper(**(scraper_config or {}))
        self.db_manager = DatabaseManager()
        self.processor = DataProcessor(self.db_manager)

        self.logger.info("Scraper Bot initialized successfully")

    async def run(self):
        """
        Run the complete earthquake scraping process.

        Returns:
            dict: Execution results and statistics
        """
        results = {
            'success': False,
            'events_scraped': 0,
            'events_processed': 0,
            'events_inserted': 0,
            'errors': []
        }

        try:
            self.logger.info("Starting earthquake data scraping process")

            # Step 1: Connect to database
            if not await self.db_manager.test_connection():
                raise Exception("Failed to connect to database")

            # Step 2: Create table if not exists
            await self.db_manager.create_tables()

            # Step 3: Scrape earthquake data
            self.logger.info("Scraping earthquake data...")
            earthquake_events = await self.scraper.fetch_earthquake_data()
            results['events_scraped'] = len(earthquake_events)

            if not earthquake_events:
                self.logger.warning("No earthquake events found")
                results['success'] = True
                return results

            # Step 4: Process earthquake data
            self.logger.info("Processing earthquake data...")
            processed_rows = await self.processor.process_earthquake_data(earthquake_events)
            results['events_processed'] = len(processed_rows)

            # Step 5: Insert data into database
            if processed_rows:
                self.logger.info("Inserting data into database...")

                new_events = await self.db_manager.filter_new_events(processed_rows)
                results['events_inserted'] = len(new_events)

                if await self.db_manager.insert_earthquake_data(processed_rows):
                    self.logger.info(
                        f"Database insertion completed. {len(new_events)} new events "
                        f"inserted out of {len(processed_rows)} processed"
                    )

                    # Process critical infrastructure for new events
                    if new_events:
                        await self._process_critical_infrastructure(new_events)
            else:
                results['events_inserted'] = 0

            results['success'] = True
            self.logger.info("Earthquake scraping process completed successfully")

        except Exception as e:
            self.logger.error(f"Error during earthquake scraping process: {e}")
            results['errors'].append(str(e))

        finally:
            # Clean up
            await self.db_manager.close()
            await self.scraper.close()

        return results

    async def _process_critical_infrastructure(self, new_events):
        """
        Process critical infrastructure for new earthquake events.

        Args:
            new_events (list): List of processed earthquake data tuples
        """
        try:
            self.logger.info("Processing critical infrastructure for new earthquake events...")

            total_infrastructure_found = 0

            for processed_row in new_events:
                # Row structure:
                # event_id(0), event_name(1), dt_with_tz(2), latitude(3), longitude(4),
                # event_type(5), magnitude(6), depth(7), empirical_radius_adj(8),
                # strong_radius_adj(9), max_radius_adj(10), empirical_area(11),
                # strong_area(12), max_area(13)
                event_id = processed_row[0]
                event_name = processed_row[1]
                latitude = processed_row[3]
                longitude = processed_row[4]
                magnitude = processed_row[6]
                depth = processed_row[7]
                empirical_radius_adj = processed_row[8]
                strong_radius_adj = processed_row[9]
                max_radius_adj = processed_row[10]

                self.logger.info(
                    f"Finding critical infrastructure for earthquake {event_id} "
                    f"(magnitude {magnitude}, max_radius {max_radius_adj}km)"
                )

                infrastructure_list = await self.processor.find_critical_infrastructure(
                    latitude, longitude, max_radius_adj
                )

                if infrastructure_list:
                    infrastructure_ids = await self.db_manager.insert_critical_infrastructure(
                        infrastructure_list
                    )

                    if infrastructure_ids:
                        infra_by_osm_id = {
                            item['osm_id']: item for item in infrastructure_list
                        }
                        data = []
                        for osm_id in infrastructure_ids:
                            infra_data = infra_by_osm_id.get(osm_id)
                            if infra_data:
                                distance_km = infra_data.get('distance_km', 0.0)
                                ml_input = {
                                    "magnitude": magnitude,
                                    "depth_km": depth,
                                    "distance_km": infra_data.get('distance_km', 'Unknown'),
                                    "category": infra_data.get('category', 'Unknown'),
                                    "amenity_type": infra_data.get('amenity_type', 'Unknown'),
                                    "inside_strong_radius": distance_km < strong_radius_adj,
                                    "inside_empirical_radius": (
                                        strong_radius_adj <= distance_km < empirical_radius_adj
                                    ),
                                    "inside_max_radius": (
                                        empirical_radius_adj <= distance_km < max_radius_adj
                                    )
                                }

                                data.append({
                                    'osm_id': osm_id,
                                    'distance_meters': infra_data.get('distance_meters', 0.0),
                                    'distance_km': infra_data.get('distance_km', 0.0),
                                    'urgency': predict_single(ml_input),
                                })

                        # Link infrastructure to earthquake event
                        await self.db_manager.link_infrastructure_to_earthquake(event_id, data)
                        total_infrastructure_found += len(infrastructure_list)

                        self.logger.info(
                            f"Linked {len(infrastructure_ids)} infrastructure items to "
                            f"earthquake {event_id}"
                        )
                    else:
                        self.logger.warning(
                            f"Failed to insert infrastructure for earthquake {event_id}"
                        )

                    if self.db_manager:
                        try:
                            description = (
                                f"Map updated with infrastructure data for "
                                f"{event_name.split('-')[1].strip()} region"
                            )
                            await self.db_manager.add_system_log('Map Update', description)
                        except Exception as e:
                            self.logger.warning(f"Failed to log map update: {e}")

                else:
                    self.logger.info(f"No critical infrastructure found near earthquake {event_id}")

            self.logger.info(
                f"Critical infrastructure processing completed. "
                f"Total infrastructure items found: {total_infrastructure_found}"
            )

        except Exception as e:
            self.logger.error(f"Error processing critical infrastructure: {e}")

    async def test_connections(self):
        """
        Test all component connections.

        Returns:
            dict: Test results for all components
        """
        self.logger.info("Testing all component connections...")

        db_connected = await self.db_manager.test_connection()
        scraper_result = await self.scraper.test_connection()

        results = {
            'database': {'connected': db_connected},
            'scraper': scraper_result,
            'overall_status': 'unknown'
        }

        if db_connected and scraper_result['connected']:
            results['overall_status'] = 'all_ok'
        elif db_connected:
            results['overall_status'] = 'database_only'
        elif scraper_result['connected']:
            results['overall_status'] = 'scraper_only'
        else:
            results['overall_status'] = 'failed'

        return results

    async def get_statistics(self):
        """
        Get statistics about the current state.

        Returns:
            dict: Statistics about scraped and stored data
        """
        stats = {
            'database_records': 0,
            'available_events': 0,
            'connection_status': 'unknown'
        }

        try:
            db_connected = await self.db_manager.test_connection()
            if db_connected:
                stats['connection_status'] = 'database_ok'

            scraper_result = await self.scraper.test_connection()
            if scraper_result['connected']:
                stats['available_events'] = scraper_result['event_count']
                if db_connected:
                    stats['connection_status'] = 'all_ok'
                else:
                    stats['connection_status'] = 'scraper_only'

        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            stats['connection_status'] = 'error'

        return stats

    async def run_with_retry(self, max_retries=3, retry_delay=60):
        """
        Run the scraping process with retry logic.

        Args:
            max_retries (int): Maximum number of retry attempts
            retry_delay (int): Delay between retries in seconds

        Returns:
            dict: Final execution results
        """
        for attempt in range(max_retries):
            self.logger.info(f"Starting scraping attempt {attempt + 1}/{max_retries}")

            results = await self.run()

            if results['success']:
                self.logger.info("Scraping completed successfully")
                return results

            if attempt < max_retries - 1:
                self.logger.warning(f"Scraping failed, retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
            else:
                self.logger.error("All scraping attempts failed")

        return results