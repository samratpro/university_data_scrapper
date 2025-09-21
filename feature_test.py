from time import sleep
from bs4 import BeautifulSoup as bs
import random
import urllib3
from http.cookiejar import CookieJar
import logging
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

bachelor_subjects_filter = [
    # Science
    "Physics", "Chemistry", "Biology", "Mathematics", "Statistics", "Zoology", "Botany",
    "Microbiology", "Biochemistry", "Genetics", "Earth Science",
    "Geology", "Astronomy", "Fisheries","Marine Biology", "Applied Mathematics", "Life Sciences",
    "Nanoscience", "Forensic", "Nuclear", "Renewable Energy", "Nutrition",
    # Engineering & Technology
    "Civil", "Mechanical", "Electrical", "Electronics",
    "Computer", "Software", "Chemical", "Biomedical",
    "Aerospace", "Aeronautical","Avionics", "Mechatronics", "Robotics", "Petroleum",
    "Telecommunication", "Automobile", "Automotive", "Environmental",
    "Mining", "Industrial", "Marine", "Artificial Intelligence", "AI", "Cybersecurity", "Network",
    "Communication", "Textile", "Production",
    # Medical & Health Sciences
    "Medicine", "Surgery", "Dentistry", "Nursing", "Pharmacy", "Public Health", "Physiotherapy",
    "Occupational Therapy", "Biomedical Science", "Medical Laboratory Technology", "Nutrition and Dietetics",
    "Clinical Medicine", "Radiology", "Optometry", "Pathology", "Psychology", "Anatomy", "Physiology",
    "Health Administration", "Speech and Hearing",
    # Commerce & Management
    "Accounting", "Finance", "Business", "BBA", "HRM", "Marketing", "Human Resource Management",
    "Banking", "Insurance", "commerce", "Supply Chain Management", "Economics", "Management",
    "Entrepreneurship", "Retail Management", "Auditing",
    "Investment Management", "Actuarial Science", "Commerce", "Economics", "Logistics Management",
    # Arts & Humanities
    "History", "Political Science", "Sociology", "Philosophy", "Geography", "Anthropology",
    "Psychology", "Linguistics", "English Literature", "Foreign Languages",
    "Gender Studies", "Area Studies", "Archaeology", "Religious Studies", "Islamic Studies",
    "Fine Arts", "Musicology", "Photography",
    # Law & Legal Studies
    "Law", "LLB", "Criminology", "Forensic", "International Law", "Corporate Law",
    "Cyber Law", "Environmental Law", "Intellectual Property Law",
    # Education & Teaching
    "Education", "Childhood Education", "Special Education", "Physical Education",
    # Media & Communication
    "Journalism", "Mass Communication", "Media", "Advertising", "Film","Cinema", "Broadcasting","Digital Marketing",
    # Design & Architecture
    "Architecture", "Interior Design", "Fashion Design", "Graphic Design", "Planning", "Landscape Architecture",
    # Agriculture & Environment
    "Agriculture", "Horticulture", "Forestry", "Fisheries", "Animal Science", "Soil Science",
    # Hospitality & Tourism
    "Hotel Management", "Hospitality", "Tourism",
    # Social Services
    "Social",
    # Aviation & Maritime
    "Aviation", "Transportation",
    # Library & Information Science
    "Library Science",
    # Other Specialized
    "religion", "Islamic", "Military", "Sports", "Yoga", "Biotechnology", "Neuroscience"
]



# URL to scrape
url = 'https://edurank.org/uni/aachen-university-of-applied-sciences/'  #https://edurank.org/uni/hebei-university/


# Make the initial request
logger.debug(f"Initiating request to main URL: {url}")
response = http.request('GET', url, retries=urllib3.Retry(total=5, backoff_factor=1))

# Parse the HTML content
soup = bs(response.data, 'html.parser')

bachelor_cost, masters_cost, phd_cost = '', '', ''

fix_bachelor_subject, fix_master_subject, fix_phd_subject = '', '', ''
subject_sections = soup.find_all("section")
for subject_section in subject_sections:
    if "programs and degrees" in subject_section.text.lower():
        subject_table = subject_section.find_all("table")
        if subject_table:
            if len(subject_table) == 1:
                subject_body = subject_table[0].find("tbody")
                try:
                    subject_rows = subject_body.find_all("tr")
                    for subject_row in subject_rows:
                        subject_name = subject_row.find("th").text.strip()
                        if subject_row.find_all("td")[0].text.strip() == "Yes":
                            fix_bachelor_subject += f"{subject_name}, "
                        if subject_row.find_all("td")[1].text.strip() == "Yes":
                            fix_master_subject += f"{subject_name}, "
                        if subject_row.find_all("td")[2].text.strip() == "Yes":
                            fix_phd_subject += f"{subject_name}, "
                except:
                    try:
                        tds_sub = subject_body.find_all("td")
                        tds_sub_i = 0
                        for tds in tds_sub:
                            if tds_sub_i == 0:
                                fix_bachelor_subject += tds.text.strip() + ', '
                            if tds_sub_i == 1:
                                fix_master_subject += tds.text.strip() + ', '
                            if tds_sub_i == 2:
                                fix_phd_subject += tds.text.strip() + ', '
                            tds_sub_i += 1
                    except:
                        pass
            else:
                try:
                    subject_body = subject_table[1].find("tbody")
                    tds_sub_i = 0
                    tds_sub = subject_body.find_all("td")
                    for tds in tds_sub:
                        if tds_sub_i == 0:
                            fix_bachelor_subject += tds.text.strip() + ', '
                        if tds_sub_i == 1:
                            fix_master_subject += tds.text.strip() + ', '
                        if tds_sub_i == 2:
                            fix_phd_subject += tds.text.strip() + ', '
                        tds_sub_i += 1
                except:
                    pass

print("Bachelor Subjects: ", fix_bachelor_subject, "\n\n")
print("Master Subjects: ", fix_master_subject, "\n\n")
print("PhD Subjects: ", fix_phd_subject, "\n\n")
