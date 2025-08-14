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
url = 'https://edurank.org/uni/bangabandhu-sheikh-mujib-medical-university/'

try:
    # Make the initial request
    logger.debug(f"Initiating request to main URL: {url}")
    response = http.request('GET', url, retries=urllib3.Retry(total=5, backoff_factor=1))

    # Parse the HTML content
    soup = bs(response.data, 'html.parser')

    bachelor_subjects, master_subjects, phd_subjects = '', '', ''
    subject_table = soup.find("table", {"class": "table-collapsing table-collapsing--collapsed"})
    trs = subject_table.find_all("tr") if subject_table else []
    subject_i = 1
    for tr in trs:
        subjects = tr.find("td").text.strip()
        subject_title = tr.find("th").text.strip()
        if subject_i == 1:
            if "master" in subject_title.lower():
                master_subjects += subjects
            elif "phd" in subject_title.lower():
                phd_subjects += subjects
            else:
                bachelor_subjects += subjects
        elif subject_i == 2:
            if "bachelor" in subject_title.lower():
                bachelor_subjects += subjects
            elif "phd" in subject_title.lower():
                phd_subjects += subjects
            else:
                master_subjects += subjects
        elif subject_i == 3:
            if "bachelor" in subject_title.lower():
                bachelor_subjects += subjects
            elif "master" in subject_title.lower():
                master_subjects += subjects
            else:
                phd_subjects += subjects
        subject_i += 1
    if not bachelor_subjects:
        for subject in bachelor_subjects_filter:
            if subject.lower() in soup.text.lower():
                bachelor_subjects += f"{subject}, "

    print("Bachelor Subjects:", bachelor_subjects.strip(), '\n')
    print("Master Subjects:", master_subjects.strip(), '\n')
    print("PhD Subjects:", phd_subjects.strip(), '\n')

except Exception as e:
    logger.error(f"Failed to fetch or parse the main webpage: {str(e)}")