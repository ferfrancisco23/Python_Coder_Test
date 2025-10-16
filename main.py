import undetected_chromedriver as uc
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.common.exceptions import NoSuchElementException
from urllib.parse import urlparse
import re
import pandas as pd
import time

url = 'http://hiring.cafe/?searchState=%7B%22locations%22%3A%5B%7B%22id%22%3A%22ZhY1yZQBoEtHp_8UErzY%22%2C%22types%22%3A%5B%22administrative_area_level_1%22%5D%2C%22address_components%22%3A%5B%7B%22long_name%22%3A%22New+York%22%2C%22short_name%22%3A%22NY%22%2C%22types%22%3A%5B%22administrative_area_level_1%22%5D%7D%2C%7B%22long_name%22%3A%22United+States%22%2C%22short_name%22%3A%22US%22%2C%22types%22%3A%5B%22country%22%5D%7D%5D%2C%22formatted_address%22%3A%22New+York%2C+United+States%22%2C%22population%22%3A19274244%2C%22workplace_types%22%3A%5B%5D%2C%22options%22%3A%7B%22flexible_regions%22%3A%5B%22anywhere_in_country%22%2C%22anywhere_in_continent%22%2C%22anywhere_in_world%22%5D%7D%7D%5D%2C%22searchQuery%22%3A%22marketing+director%22%2C%22dateFetchedPastNDays%22%3A14%7D'

# initialize selenium chromedriver
service = ChromeService('/chromedriver/chromedriver.exe')
hiringcafe_driver = uc.Chrome(service=service)
hiringcafe_driver.get(url)
last_height = 0

# wait for cards to appear, scroll to the bottom of the page
WebDriverWait(hiringcafe_driver, 60).until(ec.presence_of_element_located((By.XPATH, '//*[@id="__next"]/div[1]/div[2]/div/div/div[4]/div/div[1]/div[1]/div/div[1]')))

while True:
    hiringcafe_driver.execute_script('window.scrollBy(0, 5000)')
    time.sleep(4)

    new_height = hiringcafe_driver.execute_script('return document.body.scrollHeight')

    if new_height == last_height:
        break
    else:
        last_height = new_height

# get all cards, scrape data from cards
job_cards = hiringcafe_driver.find_elements(By.CSS_SELECTOR, 'div.relative.bg-white.rounded-xl.border.border-gray-200.shadow.hover\\:border-gray-500.md\\:hover\\:border-gray-200')

jobs = []

for card in job_cards:
    def get_text_by_css(selector):
        element_value = card.find_elements(By.CSS_SELECTOR, selector)
        return element_value[0].text if element_value else ""

    job_url = card.find_element(By.CSS_SELECTOR, 'a.flex.items-center.text-xs.font-medium').get_attribute('href')
    job_title = get_text_by_css('span.w-full.font-bold.text-start.line-clamp-2')
    if not job_title: job_title = get_text_by_css('span.w-full.font-bold.text-start.line-clamp-3')
    company = get_text_by_css('span.line-clamp-3.font-light')
    salary = get_text_by_css('span.border.rounded.text-xs.px-1.flex-none.border-green-600.text-green-800')
    location = get_text_by_css('span.line-clamp-2')

    try:
        employment_type = card.find_element(By.CSS_SELECTOR, 'span.border.rounded.text-xs.px-1.flex-none.border-cyan-700.text-cyan-700').text
    except NoSuchElementException:
        work_setup = card.find_elements(By.CSS_SELECTOR, 'span.border.rounded.text-xs.px-1.flex-none.text-black.border-gray-400')
        employment_type = work_setup[0].text
        workplace_type = work_setup[1].text
    else:
        workplace_type = card.find_element(By.CSS_SELECTOR, 'span.border.rounded.text-xs.px-1.flex-none.text-black.border-gray-400').text


    apply_source = urlparse(hiringcafe_driver.current_url).hostname
    remote = "yes" if "Remote" in employment_type else "no"

    # parse salary for min_salary and max_salary

    def parse_salary(salary_str):
        if not salary_str or salary_str.strip() == "":
            return "", ""
        # Matches $100k or $100k-150k (optional dash and number)
        match = re.match(r"\$(\d{1,3})k(?:\s*-\s*\$?(\d{1,3})k)?", salary_str.replace(",", ""))
        if not match:
            return "", ""
        min_k = match.group(1)
        max_k = match.group(2) if match.group(2) else min_k
        try:
            min_salary = int(min_k) * 1000
            max_salary = int(max_k) * 1000
            return min_salary, max_salary
        except:
            return "", ""

    min_salary, max_salary = parse_salary(salary)

    # write to CSV
    jobs.append({
        "URL": job_url,
        "Job Title": job_title,
        "Company": company,
        "Min Salary": min_salary,
        "Max Salary": max_salary,
        "Location": location,
        "Remote": remote,
        "Commitment": employment_type,
        "WorkPlace Type": workplace_type,
        "Apply Source": apply_source

    })

hiringcafe_driver.quit()
df = pd.DataFrame(jobs)
df.to_csv("marketing_director_jobs.csv", index=False)
print(f"Saved {len(jobs)} to marketing_director_jobs.csv")