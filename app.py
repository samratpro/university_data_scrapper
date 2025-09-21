from time import sleep
from bs4 import BeautifulSoup as bs
import random
import urllib3
from http.cookiejar import CookieJar
import logging
import httpx
from varsity_parse import varsity_parse
import os, csv
import threading
from queue import Queue
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import pickle

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(threadName)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('scraper.log')
    ]
)
logger = logging.getLogger(__name__)


class UniversityScraper:
    def __init__(self, num_threads=10):
        self.num_threads = num_threads
        self.file_name = 'all_university_data.csv'
        self.progress_file = 'scraper_progress.json'
        self.processed_urls_file = 'processed_urls.pkl'
        self.missing_urls_file = 'missing_universities.txt'

        # Thread-safe locks
        self.csv_lock = threading.Lock()
        self.progress_lock = threading.Lock()
        self.processed_lock = threading.Lock()

        # Load existing progress
        self.processed_urls = self.load_processed_urls()
        self.progress_data = self.load_progress()

        # Define CSV headers
        self.csv_headers = [
            "source", "continent", "country", "state", "city", "university_name",
            "world_rank", "continent_rank", "country_rank", "city_rank", "logo_img",
            "acceptance_rate", "university_type", "funding", "highest_degree",
            "website", "publications", "citations", "languages", "alternative_names",
            "founded", "accreditation", "address", "motto", "city_population",
            "bachelor_cost", "masters_cost", "phd_cost", "bachelor_subjects",
            "master_subjects", "phd_subjects", "facebook_link", "twitter_link",
            "linkedin_link", "youtube_link", "instagram_link", "alumni_link"
        ]

        # User agents for rotation
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/91.0.864.59'
        ]

    def get_http_client(self):
        """Create a thread-local HTTP client"""
        return urllib3.PoolManager(
            cert_reqs='CERT_REQUIRED',
            num_pools=5,
            maxsize=5,
            headers={
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Referer': 'https://www.google.com/',
                'Connection': 'keep-alive',
            }
        )

    def load_processed_urls(self):
        """Load previously processed URLs"""
        try:
            if os.path.exists(self.processed_urls_file):
                with open(self.processed_urls_file, 'rb') as f:
                    return set(pickle.load(f))
            return set()
        except Exception as e:
            logger.error(f"Error loading processed URLs: {e}")
            return set()

    def save_processed_urls(self):
        """Save processed URLs to file"""
        try:
            with self.processed_lock:
                with open(self.processed_urls_file, 'wb') as f:
                    pickle.dump(list(self.processed_urls), f)
        except Exception as e:
            logger.error(f"Error saving processed URLs: {e}")

    def load_progress(self):
        """Load progress data"""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r') as f:
                    return json.load(f)
            return {
                'total_sitemaps': 0,
                'processed_sitemaps': 0,
                'total_universities': 0,
                'processed_universities': 0,
                'successful_scrapes': 0,
                'failed_scrapes': 0,
                'start_time': None,
                'last_update': None
            }
        except Exception as e:
            logger.error(f"Error loading progress: {e}")
            return {}

    def save_progress(self):
        """Save progress data"""
        try:
            with self.progress_lock:
                self.progress_data['last_update'] = datetime.now().isoformat()
                with open(self.progress_file, 'w') as f:
                    json.dump(self.progress_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving progress: {e}")

    def update_progress(self, **kwargs):
        """Update progress counters"""
        with self.progress_lock:
            for key, value in kwargs.items():
                if key in self.progress_data:
                    if isinstance(value, int):
                        self.progress_data[key] += value
                    else:
                        self.progress_data[key] = value
        self.save_progress()

    def write_to_csv(self, data):
        """Thread-safe CSV writing"""
        try:
            with self.csv_lock:
                file_exists = os.path.isfile(self.file_name)
                with open(self.file_name, mode='a', newline='', encoding='utf-8') as file:
                    writer = csv.DictWriter(file, fieldnames=self.csv_headers)
                    if not file_exists:
                        writer.writeheader()
                    writer.writerow(data)
            return True
        except Exception as e:
            logger.error(f"Error writing to CSV: {e}")
            return False

    def write_missing_url(self, url):
        """Write missing URL to file"""
        try:
            with open(self.missing_urls_file, "a") as f:
                f.write(f"{url}\n")
        except Exception as e:
            logger.error(f"Error writing missing URL: {e}")

    def process_university_url(self, url, thread_id):
        """Process a single university URL"""
        try:
            # Check if already processed
            with self.processed_lock:
                if url in self.processed_urls:
                    logger.info(f"Thread-{thread_id}: URL already processed: {url}")
                    return True

                # Mark as being processed
                self.processed_urls.add(url)

            logger.info(f"Thread-{thread_id}: Processing university: {url}")

            # Add random delay to avoid overwhelming the server
            sleep(random.uniform(0.5, 2.0))

            # Parse university data
            varsity_data = varsity_parse(url)

            if varsity_data:
                if self.write_to_csv(varsity_data):
                    logger.info(f"Thread-{thread_id}: Successfully scraped and saved: {url}")
                    self.update_progress(successful_scrapes=1)
                    return True
                else:
                    logger.error(f"Thread-{thread_id}: Failed to write CSV for: {url}")
                    self.update_progress(failed_scrapes=1)
                    return False
            else:
                logger.warning(f"Thread-{thread_id}: No data returned for: {url}")
                self.write_missing_url(url)
                self.update_progress(failed_scrapes=1)
                return False

        except Exception as e:
            logger.error(f"Thread-{thread_id}: Error processing {url}: {e}")
            self.update_progress(failed_scrapes=1)
            return False
        finally:
            self.update_progress(processed_universities=1)
            # Save progress every 10 processed URLs
            if self.progress_data['processed_universities'] % 10 == 0:
                self.save_processed_urls()

    def get_all_university_urls(self):
        """Extract all university URLs from sitemaps"""
        logger.info("Starting to collect university URLs from sitemaps...")
        university_urls = []

        try:
            http = self.get_http_client()
            xml_sitemap = "https://edurank.org/sitemap_index.xml"
            xml_response = http.request('GET', xml_sitemap)

            if xml_response.status != 200:
                logger.error(f"Failed to fetch sitemap index: {xml_response.status}")
                return []

            xml_soup = bs(xml_response.data, 'html.parser')
            sitemaps = xml_soup.find_all('sitemap')

            self.update_progress(total_sitemaps=len([s for s in sitemaps if "/uni-sitemap" in s.find('loc').text]))

            for sitemap in sitemaps:
                loc = sitemap.find('loc').text
                if "/uni-sitemap" in loc:
                    try:
                        logger.info(f"Processing sitemap: {loc}")
                        xml_uni_response = http.request('GET', loc)

                        if xml_uni_response.status == 200:
                            xml_uni_soup = bs(xml_uni_response.data, 'html.parser')
                            xml_uni_urls = xml_uni_soup.find_all('url')

                            for xml_uni_url in xml_uni_urls:
                                xml_uni_loc = xml_uni_url.find('loc').text
                                # Filter out non-university pages
                                if not "/alumni/" in xml_uni_loc and not "/rankings/" in xml_uni_loc:
                                    university_urls.append(xml_uni_loc)

                            self.update_progress(processed_sitemaps=1)
                            logger.info(f"Found {len(xml_uni_urls)} URLs in sitemap: {loc}")
                        else:
                            logger.error(f"Failed to fetch sitemap: {loc}, status: {xml_uni_response.status}")

                    except Exception as e:
                        logger.error(f"Error processing sitemap {loc}: {e}")
                        continue

            # Remove duplicates and already processed URLs
            university_urls = list(set(university_urls))
            with self.processed_lock:
                university_urls = [url for url in university_urls if url not in self.processed_urls]

            self.update_progress(total_universities=len(university_urls))
            logger.info(f"Total unique university URLs to process: {len(university_urls)}")

            return university_urls

        except Exception as e:
            logger.error(f"Error getting university URLs: {e}")
            return []

    def run_scraper(self):
        """Main scraper function with multi-threading"""
        start_time = datetime.now()
        self.update_progress(start_time=start_time.isoformat())

        logger.info(f"Starting university scraper with {self.num_threads} threads...")

        # Get all university URLs
        university_urls = self.get_all_university_urls()

        if not university_urls:
            logger.error("No university URLs found to process")
            return

        logger.info(f"Starting to scrape {len(university_urls)} universities using {self.num_threads} threads...")

        # Process URLs using ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=self.num_threads, thread_name_prefix="Scraper") as executor:
            # Submit all tasks
            future_to_url = {
                executor.submit(self.process_university_url, url, i % self.num_threads): url
                for i, url in enumerate(university_urls)
            }

            # Process completed tasks
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    result = future.result()
                    if result:
                        logger.info(f"Successfully completed: {url}")
                    else:
                        logger.warning(f"Failed to process: {url}")
                except Exception as e:
                    logger.error(f"Exception occurred while processing {url}: {e}")

        # Final save
        self.save_processed_urls()
        self.save_progress()

        # Print final statistics
        end_time = datetime.now()
        duration = end_time - start_time

        logger.info("=" * 60)
        logger.info("SCRAPING COMPLETED")
        logger.info("=" * 60)
        logger.info(f"Total duration: {duration}")
        logger.info(f"Total universities found: {self.progress_data['total_universities']}")
        logger.info(f"Universities processed: {self.progress_data['processed_universities']}")
        logger.info(f"Successful scrapes: {self.progress_data['successful_scrapes']}")
        logger.info(f"Failed scrapes: {self.progress_data['failed_scrapes']}")
        logger.info(f"Success rate: {(self.progress_data['successful_scrapes'] / max(1, self.progress_data['processed_universities']) * 100):.2f}%")
        logger.info("=" * 60)


def main():
    scraper = UniversityScraper(num_threads=10)
    scraper.run_scraper()


if __name__ == "__main__":
    main()