from time import sleep
from bs4 import BeautifulSoup as bs
import random
import urllib3
from http.cookiejar import CookieJar
import logging
import csv
import os
from varsity_parse import varsity_parse

# Set up logging with a more detailed format
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Output to console
        logging.FileHandler('scraper.log')  # Save logs to a file for later analysis
    ]
)
logger = logging.getLogger(__name__)

# Initialize a CookieJar to handle cookies
cookie_jar = CookieJar()

# Define a list of User-Agent strings
user_agents = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
]

# Create a PoolManager instance with cookie support
http = urllib3.PoolManager(
    cert_reqs='CERT_REQUIRED',
    num_pools=10,
    maxsize=10,
    headers={
        'User-Agent': random.choice(user_agents),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.google.com/',
        'Connection': 'keep-alive',
    }
)

# URL to scrape
url = 'https://edurank.org/geo/as/'
file_name = 'asia.csv'

# Define CSV headers based on varsity_parse return fields
csv_headers = [
    "source", "continent", "country", "state", "city", "university_name",
    "world_rank", "continent_rank", "country_rank", "city_rank", "logo_img",
    "acceptance_rate", "university_type", "funding", "highest_degree",
    "website", "publications", "citations", "languages", "alternative_names",
    "founded", "accreditation", "address", "motto", "city_population",
    "bachelor_cost", "masters_cost", "phd_cost", "bachelor_subjects",
    "master_subjects", "phd_subjects", "facebook_link", "twitter_link",
    "linkedin_link", "youtube_link", "instagram_link", "alumni_link"
]


# Function to write/append to CSV
def write_to_csv(data, file_name, headers):
    # Check if file exists to determine if headers need to be written
    file_exists = os.path.isfile(file_name)

    with open(file_name, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        # Write headers only if file doesn't exist
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)


try:
    # Make the initial request
    logger.debug(f"Initiating request to main URL: {url}")
    response = http.request('GET', url, retries=urllib3.Retry(total=5, backoff_factor=1))

    if response.status == 200:
        soup = bs(response.data, 'html.parser')
        logger.info("Successfully parsed main page HTML")

        # Find all country divs
        all_countries_soup = soup.find_all("div", class_="item-geos")
        logger.info(f"Found {len(all_countries_soup)} country elements")

        if not all_countries_soup:
            logger.warning("No country elements found with class 'item-geos'. Check selector or page structure.")

        country_index = 1
        for country in all_countries_soup:
            print(f"Country Index: {country_index}")
            country_url = country.find("a", href=True)
            if not country_url:
                logger.warning("No <a> tag with href found in country element")
                continue

            country_href = country_url['href']
            country_name = country_url.get_text(strip=True) or "Unknown Country"
            logger.info(f"Processing country: {country_name} ({country_href})")
            sleep(random.uniform(1, 3))  # Random delay to avoid rate-limiting

            try:
                logger.debug(f"Fetching country URL: {country_href}")
                country_res = http.request('GET', country_href, retries=urllib3.Retry(total=5, backoff_factor=1))

                if country_res.status == 200:
                    city_soup = bs(country_res.data, 'html.parser')
                    city_urls = city_soup.find_all("div", class_="item-geos")
                    logger.info(f"Found {len(city_urls)} city elements for {country_name}")

                    if not city_urls:
                        logger.warning(f"No city elements found for {country_name}. Check selector.")

                    for city in city_urls:
                        city_url = city.find("a", href=True)
                        if not city_url:
                            logger.warning(f"No <a> tag with href found in city element for {country_name}")
                            continue

                        city_href = city_url.get('href')
                        city_name = city_url.get_text(strip=True) or "Unknown City"
                        logger.info(f"Processing city: {city_name} ({city_href})")
                        sleep(random.uniform(1, 3))  # Random delay

                        try:
                            city_response = http.request('GET', city_href,
                                                         retries=urllib3.Retry(total=5, backoff_factor=1))

                            if city_response.status == 200:
                                city_soup = bs(city_response.data, 'html.parser')
                                varsity_urls = city_soup.find_all("a", {"translate": "no"})
                                logger.info(f"Found {len(varsity_urls)} university URLs in {city_name}")

                                if not varsity_urls:
                                    logger.warning(
                                        f"No university URLs found in {city_name}. Check selector 'a[translate=no]'.")

                                for varsity_url in varsity_urls:
                                    university_href = varsity_url.get('href')
                                    university_name = varsity_url.get_text(strip=True) or "Unknown University"
                                    print(f"University URL: {university_href}")
                                    varsity_data = varsity_parse(university_href)
                                    print(f"University Data: {varsity_data}")
                                    if varsity_data:
                                        # Append university data to CSV
                                        try:
                                            write_to_csv(varsity_data, file_name, csv_headers)
                                            logger.info(f"Successfully wrote data for {university_name} to {file_name}")
                                        except Exception as e:
                                            logger.error(f"Error writing data for {university_name} to CSV: {str(e)}")

                            else:
                                logger.error(f"Failed to fetch city page {city_href}. Status: {city_response.status}")
                                logger.debug(f"City page response content: {city_response.data.decode()[:1000]}")

                        except Exception as e:
                            logger.error(f"Error fetching city page {city_href}: {str(e)}")

                else:
                    logger.error(f"Failed to fetch country page {country_href}. Status: {country_res.status}")
                    logger.debug(f"Country page response content: {country_res.data.decode()[:1000]}")

            except Exception as e:
                logger.error(f"Error fetching country page {country_href}: {str(e)}")
            country_index += 1

    else:
        logger.error(f"Failed to fetch main page. Status code: {response.status}")
        logger.debug(f"Main page response content: {response.data.decode()[:1000]}")

except Exception as e:
    logger.error(f"Failed to fetch or parse the main webpage: {str(e)}")