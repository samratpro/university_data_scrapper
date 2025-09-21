from bs4 import BeautifulSoup as bs
import random
import urllib3
from http.cookiejar import CookieJar
import logging
import httpx
from urllib.parse import urljoin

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

# https://edurank.org/geo/
def varsity_parse(url):
    print("Parsing URL:", url)
    response = http.request('GET', url, retries=urllib3.Retry(total=5, backoff_factor=1))
    if response.status != 200:
        print(f"Failed to retrieve the page. Status code: {response.status}")
        return {}
    soup = bs(response.data, 'html.parser')
    continent, country, state, city, university_name = '', '', '', '', ''
    try:
        nav_soup = soup.find("nav", {"aria-label": "breadcrumb"})
        if nav_soup:
            spans = nav_soup.find_all("span")
            if len(spans) == 5:
                continent = spans[1].text.strip() if len(spans) > 1 else ""
                country = spans[2].text.strip() if len(spans) > 2 else ""
                state = country
                city = spans[3].text.strip() if len(spans) > 3 else ""
                university_name = spans[4].text.strip() if len(spans) > 4 else ""
            else:
                continent = spans[1].text.strip() if len(spans) > 1 else ""
                country = spans[2].text.strip() if len(spans) > 2 else ""
                state = spans[3].text.strip() if len(spans) > 3 else ""
                city = spans[4].text.strip() if len(spans) > 4 else ""
                university_name = spans[5].text.strip() if len(spans) > 5 else ""
        else:
            print("Breadcrumb navigation not found on the page.")

    except IndexError:
        print("Error: Could not extract information from the breadcrumb. The structure might have changed.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

    logo_img = ''
    logo = soup.find("img", {"class": "logos--uni-page"})
    if logo:
        if "png" in logo.get("src"):
            logo_img = logo.get("src")
    else:
        print("Logo image not found on the page.")

    world_rank, continent_rank, country_rank, city_rank = '', '', '', ''
    if soup.find("td", {"class": "ranks__rank"}):
        try:
            world_rank = soup.find_all("span", {"class": "ranks__place"})[0].text.strip()
        except:
            pass
        try:
            continent_rank = soup.find_all("span", {"class": "ranks__place"})[1].text.strip()
        except:
            pass
        try:
            country_rank = soup.find_all("span", {"class": "ranks__place"})[2].text.strip()
        except:
            pass
        try:
            city_rank = soup.find_all("span", {"class": "ranks__place"})[3].text.strip()
        except:
            pass

    def filter_dict(filter_list, td_dicts):
        for x in filter_list:
            if x in td_dicts.keys():
                return td_dicts[x]

    data = {}
    for div in soup.find_all("div", class_="col-6"):
        dt = div.find("dt", class_="dl-data__name")
        dd = div.find("dd", class_="dl-data__data")
        if dt and dd:
            data[dt.text.strip()] = dd.text.strip()
    for div in soup.find_all("div", class_="col-12"):
        dt = div.find("dt", class_="dl-data__name")
        dd = div.find("dd", class_="dl-data__data")
        if dt and dd:
            data[dt.text.strip()] = dd.text.strip()

    acceptance_rate = filter_dict(["Acceptance rate"], data) or ""
    university_type = filter_dict(["Type"], data) or ""
    funding = filter_dict(["Funding"], data) or ""
    highest_degree = filter_dict(["Highest Degree"], data) or ""
    website = filter_dict(["Website"], data) or ""
    publications = filter_dict(["Publications"], data) or ""
    citations = filter_dict(["Citations"], data) or ""
    languages = filter_dict(["Languages"], data) or ""

    td_dicts = {}
    trs = soup.find_all('tr')
    for trs_2 in trs:
        trs_str = str(trs_2).replace("</th>", "</td>").replace("<th>", "<td>").replace("<th", "<td").strip()
        trs_soup = bs(trs_str, "html.parser")
        # print(trs_soup)
        trs_td = trs_soup.find_all("td")
        if len(trs_td) == 2:
            first_td = trs_td[0].text.strip().encode("utf-8").decode()
            second_td = trs_td[1].text.strip().encode("utf-8").decode()
            td_dicts[first_td] = second_td

    alternative_names = filter_dict(["Alternative names"], td_dicts) or ""
    founded = filter_dict(["Founded"], td_dicts) or ""
    accreditation = filter_dict(["Accreditation"], td_dicts) or ""
    address = filter_dict(["Address"], td_dicts) or ""
    motto = filter_dict(["Motto"], td_dicts) or ""
    city_population = filter_dict(["City population"], td_dicts) or ""

    bachelor_cost, masters_cost, phd_cost = '', '', ''
    section_all = soup.find_all("section")
    for section in section_all:
        h2 = section.find("h2")
        if h2 and "tuition" in h2.text.lower():
            table = section.find("table")
            if table:
                table_string = str(table).replace("th", 'td')
                table = bs(table_string, 'html.parser')
                trs = table.find_all("tr")
                cost_i = 1
                for tr in trs:
                    tds = tr.find_all('td')
                    if len(tds) == 2:
                        if cost_i == (2 if len(trs) > 1 else 1):
                            bachelor_cost = tds[1].text.strip()
                        elif cost_i == (3 if len(trs) > 1 else 2):
                            masters_cost = tds[1].text.strip()
                        elif cost_i == (4 if len(trs) > 1 else 3):
                            phd_cost = tds[1].text.strip()
                    elif len(tds) == 3:
                        if cost_i == (2 if len(trs) > 1 else 1):
                            bachelor_cost = tds[2].text.strip()
                        elif cost_i == (3 if len(trs) > 1 else 2):
                            masters_cost = tds[2].text.strip()
                        elif cost_i == (4 if len(trs) > 1 else 3):
                            phd_cost = tds[2].text.strip()
                    cost_i += 1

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
        else:
            if "bachelor" in subject_title.lower():
                bachelor_subjects += subjects
            elif "master" in subject_title.lower():
                master_subjects += subjects
            elif "ph" in subject_title.lower() or "doctor" in subject_title.lower():
                phd_subjects += subjects
        subject_i += 1


    social_soup = soup.find("ul", {"class": "nav justify-content-center"})
    facebook_link, twitter_link, linkedin_link, youtube_link, instagram_link = '', '', '', '', ''
    social_links = social_soup.find_all("a", href=True) if social_soup else []
    if len(social_links) > 0:
        for social_link in social_links:
            if "facebook" in social_link['href'].lower():
                facebook_link = social_link['href']
            elif "twitter" in social_link['href'].lower():
                twitter_link = social_link['href']
            elif "linkedin" in social_link['href'].lower():
                linkedin_link = social_link['href']
            elif "youtube" in social_link['href']:
                youtube_link = social_link['href']
            elif "instagram" in social_link['href']:
                instagram_link = social_link['href']
            else:
                print("No social link found.")

    # validation part ***********************
    alumni_link = ''
    alumni_response = http.request("GET", f"{url}alumni/", retries=urllib3.Retry(total=1, backoff_factor=1))
    if alumni_response.status == 200:
        alumni_link = f"{url}alumni/"

    # fix logo
    if not logo_img and website:  # Check if logo_img is empty and website is not None or empty
        try:
            favicon = httpx.get(f"https://{website}", verify=False)
            if favicon.status_code == 200:
                favicon_soup = bs(favicon.content, 'html.parser')
                link = favicon_soup.find('link', rel='icon')
                if not link:
                    link = favicon_soup.find('link', rel='shortcut icon')
                if link:
                    logo_img = link.get('href')
                    if logo_img and not logo_img.startswith('http'):
                        logo_img = urljoin(f"https://{website}", logo_img)
                    print(f"Found logo_img for {website}: {logo_img}")
                else:
                    print(f"No logo_img found for {website}")
            else:
                print(f"Failed to fetch favicon for {website}: Status code {favicon.status_code}")
        except Exception as e:
            print(f"Error fetching favicon for {website}: {e}")

    # fix highest degree
    if not highest_degree:
        if len(phd_subjects) > 0:
            highest_degree = "PhD"
        elif len(master_subjects) > 0:
            highest_degree = "Master"
        else:
            highest_degree = "Bachelor"

    # fix subjects
    fix_bachelor_subject, fix_master_subject, fix_phd_subject = '', '', ''
    if len(bachelor_subjects) == 0 or len(master_subjects) == 0 or len(phd_subjects) == 0:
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
        if len(bachelor_subjects) == 0:
            bachelor_subjects = fix_bachelor_subject
        if len(master_subjects) == 0:
            master_subjects = fix_master_subject
        if len(phd_subjects) == 0:
            phd_subjects = fix_phd_subject

    if len(bachelor_subjects) == 0:
        bachelor_subjects = "Science, Arts, Business Study"



    # print("Source : ", response.url)
    # print("continent:", continent)
    # print("country:", country)
    # print("State:", state)
    # print("city :", city)
    # print("university_name :", university_name)
    #
    # print("world_rank :", world_rank)
    # print("continent_rank:", continent_rank)
    # print("country_rank:", country_rank)
    # print("city_rank:", city_rank)
    # print("World Rank:", world_rank)
    #
    # print("Acceptance Rate:", acceptance_rate)
    # print("University Type:", university_type)
    # print("Funding:", funding)
    # print("Highest Degree:", highest_degree)
    # print("Website:", website)
    # print("Publications:", publications)
    # print("Citations:", citations)
    # print("Languages:", languages)
    #
    # print("Alternative Names:", alternative_names)
    # print("Founded:", founded)
    # print("Accreditation:", accreditation)
    # print("Address:", address)
    # print("Motto:", motto)
    # print("City Population:", city_population)
    #
    # print("Bachelor Tuition Cost:", bachelor_cost)
    # print("Masters Tuition Cost:", masters_cost)
    # print("PhD Tuition Cost:", phd_cost)
    #
    # print("Bachelor Subjects:", bachelor_subjects.strip(), '\n')
    # print("Master Subjects:", master_subjects.strip(), '\n')
    # print("PhD Subjects:", phd_subjects.strip(), '\n')
    # print("facebook_link:", facebook_link)
    # print("twitter_link:", twitter_link)
    # print("linkedin_link:", linkedin_link)
    # print("youtube_link:", youtube_link)
    # print("instagram_link:", instagram_link)
    # print("Alumni Link:", alumni_link)


    return {
        "source": url,
        "continent": continent,
        "country": country,
        "state": state,
        "city": city,
        "university_name": university_name,
        "world_rank": world_rank,
        "continent_rank": continent_rank,
        "country_rank": country_rank,
        "city_rank": city_rank,
        "logo_img": logo_img,
        "acceptance_rate": acceptance_rate,
        "university_type": university_type,
        "funding": funding,
        "highest_degree": highest_degree,
        "website": website,
        "publications": publications,
        "citations": citations,
        "languages": languages,
        "alternative_names": alternative_names,
        "founded": founded,
        "accreditation": accreditation,
        "address": address,
        "motto": motto,
        "city_population": city_population,
        "bachelor_cost": bachelor_cost,
        "masters_cost": masters_cost,
        "phd_cost": phd_cost,
        "bachelor_subjects": bachelor_subjects.strip(),
        "master_subjects": master_subjects.strip(),
        "phd_subjects": phd_subjects.strip(),
        "facebook_link": facebook_link,
        "twitter_link": twitter_link,
        "linkedin_link": linkedin_link,
        "youtube_link": youtube_link,
        "instagram_link": instagram_link,
        "alumni_link": alumni_link,
    }
