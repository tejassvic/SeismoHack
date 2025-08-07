"""
Main Scraper Bot

Orchestrates the entire earthquake data scraping process by coordinating
the scraper, processor, and database modules using async operations.
"""

import asyncio
from .scraper import EarthquakeScraper
from .processor import DataProcessor
from .database import DatabaseManager
from .logger import setup_logger, get_logger
from .ml_model import predict_single

class ScraperBot:
    """
    Main bot class that orchestrates earthquake data scraping and storage using async operations
    """
    
    def __init__(self, db_config=None, scraper_config=None):
        """
        Initialize the scraper bot
        
        Args:
            db_config (dict): Database configuration
            scraper_config (dict): Scraper configuration
        """
        # Set up logging
        self.logger = setup_logger('scraper_bot')
        
        # Initialize components
        self.scraper = EarthquakeScraper(**(scraper_config or {}))
        self.db_manager = DatabaseManager()
        self.processor = DataProcessor(self.db_manager)
        
        self.logger.info("Scraper Bot initialized successfully")
    
    async def run(self):
        """
        Run the complete earthquake scraping process
        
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
            
            # # Step 4: Process earthquake data
            self.logger.info("Processing earthquake data...")
            processed_rows = await self.processor.process_earthquake_data(earthquake_events)
            results['events_processed'] = len(processed_rows)
            
            # # Step 5: Insert data into database
            if processed_rows:
                self.logger.info("Inserting data into database...")
                
                # Get insertion statistics before inserting
                # insertion_stats = await self.db_manager.get_insertion_statistics(processed_rows)
                # self.logger.info(f"Insertion stats: {insertion_stats['new_events']} new out of {insertion_stats['total_events']} total ({insertion_stats['insertion_rate']}% new)")
                
                # Get the count of events that will actually be inserted (after filtering)
                new_events = await self.db_manager.filter_new_events(processed_rows)
                results['events_inserted'] = len(new_events)
                
                if await self.db_manager.insert_earthquake_data(processed_rows):
                # if True:
                    self.logger.info(f"Database insertion completed. {len(new_events)} new events inserted out of {len(processed_rows)} processed")
                    
                    # Process critical infrastructure for new events
                    if new_events:
                        await self._process_critical_infrastructure(new_events, earthquake_events)
            else:
                results['events_inserted'] = 0
            
            # results['success'] = True
            # self.logger.info("Earthquake scraping process completed successfully")
            
        except Exception as e:
            self.logger.error(f"Error during earthquake scraping process: {e}")
            results['errors'].append(str(e))
        
        finally:
            # Clean up
            await self.db_manager.close()
            await self.scraper.close()
        
        return results 
    
    async def _process_critical_infrastructure(self, new_events, original_events):
        """
        Process critical infrastructure for new earthquake events
        
        Args:
            new_events (list): List of processed earthquake data tuples
            original_events (list): List of original earthquake event dictionaries
        """
        try:
            self.logger.info("Processing critical infrastructure for new earthquake events...")
            
            # Create a mapping from processed rows to original events
            event_mapping = {}
            for original_event in original_events:
                event_id = original_event['event_id']
                for processed_row in new_events:
                    if processed_row[0] == event_id:  # event_id is first element
                        event_mapping[event_id] = original_event
                        break
            
            total_infrastructure_found = 0
            
            for processed_row in new_events:
                event_id = processed_row[0]
                event_name = processed_row[1]  # event_name is at index 1
                latitude = processed_row[3]
                longitude = processed_row[4]
                magnitude = processed_row[6]
                depth = processed_row[7]
                empirical_radius_adj = processed_row[8]
                strong_radius_adj = processed_row[9]
                max_radius_adj = processed_row[10]  # max_radius_adj is at index 14
                max_area = processed_row[13]  # max_area is at index 13

                # event_id, # 0
                # event_name, # 1
                # dt_with_tz, # 2
                # latitude, # 3
                # longitude, # 4
                # event_type, # 5
                # magnitude, # 6
                # depth,  # 7
                # calculations['empirical_radius_adj'], # 8
                # calculations['strong_radius_adj'], # 9
                # calculations['max_radius_adj'], # 10
                # calculations['empirical_area'], # 11
                # calculations['strong_area'], # 12
                # calculations['max_area'] # 13


                self.logger.info(f"Finding critical infrastructure for earthquake {event_id} (magnitude {magnitude}, max_area {max_area}km)")
                
                # Find critical infrastructure using calculated max_radius_adj
                infrastructure_list = await self.processor.find_critical_infrastructure(latitude, longitude, max_area)
                
                if infrastructure_list:
                    # Insert infrastructure into database
                    infrastructure_ids = await self.db_manager.insert_critical_infrastructure(infrastructure_list)

                    if infrastructure_ids:
                        # Create Data
                        def find_by_osm_id(osm_id: str, data):
                            return next((item for item in data if item['osm_id'] == osm_id), None)
                        data = []
                        for infra in infrastructure_ids:
                            infra_data = find_by_osm_id(infra, infrastructure_list)
                            if infra_data:
                                distance_km = infra_data.get('distance_km', 0.0)
                                ml_input = {
                                    "magnitude": magnitude,
                                    "depth_km": depth,
                                    "distance_km": infra_data.get('distance_km', 'Unknown'),
                                    "category": infra_data.get('category', 'Unknown'),
                                    "amenity_type": infra_data.get('amenity_type', 'Unknown'),
                                    "inside_strong_radius": distance_km < strong_radius_adj,
                                    "inside_empirical_radius": strong_radius_adj <= distance_km < empirical_radius_adj,
                                    "inside_max_radius": empirical_radius_adj <= distance_km < max_radius_adj
                                }

                                data.append({
                                    'osm_id': infra,
                                    'distance_meters': infra_data.get('distance_meters', 0.0),
                                    'distance_km': infra_data.get('distance_km', 0.0),
                                    'urgency': predict_single(ml_input),
                                })


                        # Link infrastructure to earthquake event
                        await self.db_manager.link_infrastructure_to_earthquake(event_id, data)
                        total_infrastructure_found += len(infrastructure_list)
                        
                        self.logger.info(f"Linked {len(infrastructure_ids)} infrastructure items to earthquake {event_id}")
                    else:
                        self.logger.warning(f"Failed to insert infrastructure for earthquake {event_id}")

                    if self.db_manager:
                        try:
                            description = f"Map updated with infrastructure data for {event_name.split('-')[1].strip()} region"
                            await self.db_manager.add_system_log('Map Update', description)
                        except Exception as e:
                            self.logger.warning(f"Failed to log map update: {e}")

                else:
                    self.logger.info(f"No critical infrastructure found near earthquake {event_id}")
            
            self.logger.info(f"Critical infrastructure processing completed. Total infrastructure items found: {total_infrastructure_found}")
            
        except Exception as e:
            self.logger.error(f"Error processing critical infrastructure: {e}")
    
    async def test_connections(self):
        """
        Test all component connections
        
        Returns:
            dict: Test results for all components
        """
        self.logger.info("Testing all component connections...")
        
        results = {
            'database': await self.db_manager.test_connection(),
            'scraper': await self.scraper.test_connection(),
            'overall_status': 'unknown'
        }
        
        # Determine overall status
        db_ok = results['database']['connected']
        scraper_ok = results['scraper']['connected']
        
        if db_ok and scraper_ok:
            results['overall_status'] = 'all_ok'
        elif db_ok:
            results['overall_status'] = 'database_only'
        elif scraper_ok:
            results['overall_status'] = 'scraper_only'
        else:
            results['overall_status'] = 'failed'
        
        return results
    
    async def get_statistics(self):
        """
        Get statistics about the current state
        
        Returns:
            dict: Statistics about scraped and stored data
        """
        stats = {
            'database_records': 0,
            'available_events': 0,
            'connection_status': 'unknown'
        }
        
        try:
            # Test database connection
            db_test = await self.db_manager.test_connection()
            if db_test['connected']:
                stats['database_records'] = db_test['record_count']
                stats['connection_status'] = 'database_ok'
            
            # Test scraper connection
            scraper_test = await self.scraper.test_connection()
            if scraper_test['connected']:
                stats['available_events'] = scraper_test['event_count']
                if stats['connection_status'] == 'database_ok':
                    stats['connection_status'] = 'all_ok'
                else:
                    stats['connection_status'] = 'scraper_only'
            
        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            stats['connection_status'] = 'error'
        
        return stats
    
    async def run_with_retry(self, max_retries=3, retry_delay=60):
        """
        Run the scraping process with retry logic
        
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