import time, random, json, concurrent.futures, requests, pickle, string
from datetime import datetime
from getpass import getpass
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth

# ===== CONFIGURATION ALTAR =====
CONFIG = {
    "REPORT_REASONS": ["Fake account", "Hate speech", "Harassment", "False information"],
    "THREADS": 6,
    "DELAY_RANGE": [1, 3],
    "PROXY_FILE": "proxies.txt",
    "TARGET_FILE": "targets.txt",
    "COOKIE_JAR": "cookies.pkl",
    "USER_AGENT_ROTATION": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.4 Safari/605.1.15"
    ]
}

# ===== UTILITIES =====
def random_string(n=8):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=n))

def load_proxies():
    try:
        with open(CONFIG["PROXY_FILE"]) as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []

def load_targets():
    with open(CONFIG["TARGET_FILE"]) as f:
        return [line.strip() for line in f if line.strip() and "facebook.com" in line]

def save_cookies(driver):
    pickle.dump(driver.get_cookies(), open(CONFIG["COOKIE_JAR"], "wb"))

def load_cookies(driver):
    try:
        cookies = pickle.load(open(CONFIG["COOKIE_JAR"], "rb"))
        for c in cookies:
            driver.add_cookie(c)
        return True
    except FileNotFoundError:
        return False

# ===== BROWSER SPAWNER =====
def spawn_driver(proxy=None):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    if proxy:
        options.add_argument(f"--proxy-server={proxy}")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    stealth(driver,
            user_agent=random.choice(CONFIG["USER_AGENT_ROTATION"]),
            languages=["en-US", "en"],
            vendor="Google Inc.",
            platform="Win32",
            webgl_vendor="Intel Inc.",
            renderer="Intel Iris OpenGL Engine",
            fix_hairline=True)
    return driver

# ===== FACEBOOK LOGIN =====
def login_facebook(driver, email, pwd):
    driver.get("https://mbasic.facebook.com/login")
    if load_cookies(driver):
        driver.refresh()
        if "home.php" in driver.current_url or "role='navigation'" in driver.page_source:
            return True
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "email"))).send_keys(email)
    driver.find_element(By.NAME, "pass").send_keys(pwd, Keys.RETURN)
    try:
        WebDriverWait(driver, 15).until(lambda d: "home.php" in d.current_url or "role='navigation'" in d.page_source)
        save_cookies(driver)
        return True
    except:
        return False

# ===== SINGLE REPORT =====
def report_one(driver, url):
    driver.get(url)
    time.sleep(random.uniform(*CONFIG["DELAY_RANGE"]))
    try:
        # 3-dots menu
        more = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "div[aria-label='More actions']")))
        driver.execute_script("arguments[0].click();", more)
        # Report profile
        report = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, "//span[contains(text(), 'Find Support or Report Profile')]")))
        driver.execute_script("arguments[0].click();", report)
        # Pick random reason cascade
        reason = random.choice(CONFIG["REPORT_REASONS"])
        WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, f"//span[contains(text(), '{reason}')]"))).click()
        # Next / Submit
        for btn_text in ["Next", "Submit"]:
            try:
                WebDriverWait(driver, 4).until(
                    EC.element_to_be_clickable((By.XPATH, f"//div[contains(text(), '{btn_text}')]"))).click()
                time.sleep(random.uniform(0.5, 1.5))
            except:
                pass
        # Confirmation
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Thanks for reporting')]")))
        return True
    except Exception as e:
        print(f"[✖] Fail on {url}: {e}")
        return False

# ===== THREADED MASS REPORT =====
def worker(email, pwd, proxy, targets):
    driver = spawn_driver(proxy)
    try:
        if not login_facebook(driver, email, pwd):
            print(f"[✖] Login failed for {email}")
            return
        for t in targets:
            if report_one(driver, t):
                print(f"[✔] Obliterated {t}")
            time.sleep(random.uniform(*CONFIG["DELAY_RANGE"]))
    finally:
        driver.quit()

def main():
    print("🔫 ZORG👽 FACEBOOK MASS REPORTER 🔫")
    print("Feed me share-links like https://www.facebook.com/share/1BSBMpeK21/")
    email = input("Burner email: ").strip()
    pwd = getpass("Burner password: ").strip()
    targets = load_targets()
    proxies = load_proxies() or [None]
    random.shuffle(targets)

    chunk = len(targets) // CONFIG["THREADS"]
    groups = [targets[i:i + chunk] for i in range(0, len(targets), chunk)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=CONFIG["THREADS"]) as ex:
        for g in groups:
            ex.submit(worker, email, pwd, random.choice(proxies), g)

    print("\n[👽] All targets processed. Check Facebook’s graveyard.")

if __name__ == "__main__":
    main()