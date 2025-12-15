from seleniumwire import webdriver  # <-- Selenium Wire
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.firefox_profile import FirefoxProfile
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import datetime
import time, re, sys, pymongo, requests
from bs4 import BeautifulSoup
import time
from selenium.common.exceptions import TimeoutException
import requests

class KhanijTPFetcher:
    def __init__(
        self, start_date, end_date, username, password, headless=True, mongo_port=27017
    ):
        self.start_date = start_date
        self.end_date = end_date
        self.username = username
        self.password = password

        options = Options()
        options.headless = True
        # Use your correct Firefox binary
        options.binary_location = "/usr/local/bin/firefox-esr"

        # Headless mode (required if no GUI)
        options.add_argument("--headless")

        # Reduce crashes inside Linux VMs
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        # Use your correct Geckodriver path
        service = Service("/usr/local/bin/geckodriver")


        if headless:
            options.add_argument("--headless")

        # Firefox preferences (correct for Selenium 4+)
        options.set_preference("dom.webnotifications.enabled", False)
        options.set_preference("dom.disable_open_during_load", True)
        options.set_preference("browser.tabs.warnOnClose", False)
        options.set_preference("media.autoplay.default", 0)

        # Initialize Selenium-Wire Firefox driver
        self.driver = webdriver.Firefox(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 30)

        # Initialize MongoDB connection
        self.uri = f"mongodb://192.168.1.57:{mongo_port}/"
        self.mongoClient = pymongo.MongoClient(self.uri)

        try:
            # Force a connection to check if MongoDB is accessible
            self.mongoClient.server_info()
            print(f"[INFO] Connected to MongoDB at {self.uri}")
        except Exception as e:
            print(f"[ERROR] Could not connect to MongoDB at {self.uri} - {e}")
            raise

        self.gmrDB = self.mongoClient.get_database("gmrDB")

        # Ensure collections exist
        collectionList = self.gmrDB.list_collection_names()

        if "RcrRoadData" not in collectionList:
            self.RcrRoadData = self.gmrDB.create_collection("RcrRoadData")
            print("[INFO] Created collection: RcrRoadData")
        else:
            self.RcrRoadData = self.gmrDB.get_collection("RcrRoadData")
            print("[INFO] Using existing collection: RcrRoadData")

        if "SapRecordsRcrRoad" not in collectionList:
            self.SapRecordsRcrRoad = self.gmrDB.create_collection("SapRecordsRcrRoad")
            print("[INFO] Created collection: SapRecordsRcrRoad")
        else:
            self.SapRecordsRcrRoad = self.gmrDB.get_collection("SapRecordsRcrRoad")
            print("[INFO] Using existing collection: SapRecordsRcrRoad")

    def create_or_update_rcr_road_data(self, pass_details_list):
        """
        Create or update documents in the RcrRoadData collection based on the given list of transit pass details.

        Args:
            pass_details_list (List[dict]): List of transit pass details dictionaries fetched from API.
        """
        try:
            # print(pass_details_list)
            for table_data in pass_details_list:
                # Check for existing mine info
                doc = self.SapRecordsRcrRoad.find_one({"do_no": table_data["doNumber"]})
                if doc:
                    table_data["Mine_Name"] = doc.get("mine_name")
                else:
                    print(f"No Mine found with do_number: {table_data['doNumber']}")

                # Prepare filter for upsert
                filter = {
                    "tp_number": table_data["transitPassNo"],
                    # "do_number": table_data["doNumber"],
                }

                # price
                data_price = 0
                if table_data.get("mineralSaleValue"):
                    data_price = str(table_data.get("mineralSaleValue", "0")).split()[0]
                else:
                    data_price = 0

                # get mine name
                mine_name = None
                check_sap_records_rcr_road = self.SapRecordsRcrRoad.find_one(
                    {"do_no": table_data.get("doNumber")}
                )
                if check_sap_records_rcr_road and check_sap_records_rcr_road.get(
                    "mine_name"
                ):
                    mine_name = check_sap_records_rcr_road.get("mine_name")

                # Prepare update document
                update = {
                    "$set": {
                        "tp_number": table_data["transitPassNo"],
                        "rrs_wt_date": datetime.datetime.strptime(
                            table_data["dateOfDispatche"], "%d-%b-%Y %I:%M:%S %p"
                        ),
                        "epermit_no": table_data.get("bulkPermitNo"),
                        "do_number": table_data.get("doNumber"),
                        "vehicle_no": table_data.get("vehicleNumber"),
                        "mine": mine_name,
                        "grade": re.search(
                            r"G\d+", table_data.get("mineralGrade")
                        ).group(),
                        "price": float(
                            str(table_data.get("mineralSaleValue", "0")).split()[0]
                        ),
                        "dc_tare_wt": table_data.get("tareWeight", 0.0),
                        "dc_net_wt": table_data.get("netWeight", 0.0),
                        "dc_gross_wt": table_data.get("grossWeight", 0.0),
                        "driver_name": table_data.get("driverName"),
                        "epermit_no": table_data.get("bulkPermitNo"),
                        # addes this keys
                        "tp_id": table_data.get("transitPassID"),
                        "receiver_name": table_data.get("receiverName"),
                        "unit_name": table_data.get("unitName"),
                        "mineral_nature": table_data.get("mineralNature"),
                        "transporter_mobile": table_data.get("transporterMobile"),
                        "transportation_mode": table_data.get("transportationMode"),
                        "vehicle_id": table_data.get("vehicleId"),
                        "vehicle_type_name": table_data.get("vehicleTypeName"),
                        "driver_mobileno": table_data.get("driverContactNumber"),
                        "destination": table_data.get("destination"),
                        "trip_status": table_data.get("tripStatus"),
                        "type_of_coal_dispatched": table_data.get(
                            "typeOfCoalDispatched"
                        ),
                        "sender_name": table_data.get("senderName"),
                        "address": table_data.get("address"),
                        "do_date": datetime.datetime.strptime(table_data.get("doDate"), "%d/%m/%Y"),
                        # New keys added for RCR DB
                        "grs_wt_time": None,
                        "received_gross_weight": None,
                        "tar_wt_date": None,
                        "tar_wt_time": None,
                        "received_tare_weight": None,
                        "received_net_weight": None,
                        "unloading_slip_number": None,
                        "transporter": None,
                        "secl_delivery_challan_number": None,
                        "loading_date": None,
                        "out_time": None,
                        "lr_no": None,
                        "lr_date": None,
                        "sap_po": None,
                        "line_item": None,
                        "po_date": None,
                        "start_date": None,
                        "end_date": None,
                        "slno": None,
                        "type_consumer": None,
                        "po_qty": None,
                        "po_amount": None,
                        "rcr_file": None,
                        "mine_invoice": None,
                        "rcvd_grs_wt_date": None,
                        "rcvd_grs_wt_time": None,
                        "rcvd_tar_wt_date": None,
                        "rcvd_tar_wt_time": None,
                        "tp_no": None,
                    },
                    "$setOnInsert": {
                        "grn_status": False,
                        "created_at": datetime.datetime.now(datetime.timezone.utc),

                    }
                }

                # print(f"[DEBUG] Upserting with filter: {filter}")
                # print(f"[DEBUG] Update payload: {update}")

                result = self.RcrRoadData.update_one(filter, update, upsert=True)

                # Debug: show the outcome
                if result.matched_count > 0:
                    print(
                        f"[INFO] Updated existing doc for TP {table_data['transitPassNo']}"
                    )
                elif result.upserted_id:
                    print(
                        f"[INFO] Inserted new doc for TP {table_data['transitPassNo']} "
                        f"(ID: {result.upserted_id})"
                    )
                else:
                    print(
                        f"[INFO] Upsert did not change document for TP {table_data['transitPassNo']}"
                    )
        except Exception as e:
            print(f"[ERROR] Failed in create_or_update_rcr_road_data: {e}")
            pass

    def login(self):
        """
        Log in to the Khanij portal using the provided username and password.
        """
        try:

            self.driver.get("https://khanij.cgstate.gov.in/Home/Index")

            self.wait.until(
                EC.presence_of_element_located((By.ID, "UserName"))
            ).send_keys(self.username)
            self.driver.find_element(By.ID, "Password").send_keys(self.password)

            # Solve arithmetic captcha
            captcha_text = (
                self.driver.find_element(By.ID, "capt1")
                .get_attribute("innerHTML")
                .split("=")[0]
            )
            captcha_text = captcha_text.replace("−", "-").strip()  # handle minus sign
            captcha_value = eval(captcha_text)
            self.driver.find_element(By.ID, "txtCaptcha").send_keys(str(captcha_value))

            self.driver.find_element(By.ID, "Submit").click()

            # time.sleep(5)
            # admin_elements = self.driver.find_elements(
            #     By.CLASS_NAME, "administrator"
            # )
            try:
                admin_elements = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located(
                        (By.CLASS_NAME, "administrator")
                    )
                )
                if admin_elements:
                    print(
                        f"[INFO] Found {len(admin_elements)} elements with class 'administrator'. Login successful."
                    )
                    return True
            except TimeoutException:
                return False

        except Exception as e:
            print(
                f"[ERROR] Unexpected error during login attempt:  {type(e).__name__} - {str(e)}"
            )
            return False

    def extract_table_data(self, html_response):
        """
        Extract all rows from the Mineral Receipt table as a list of dictionaries.

        Args:
            html_response (str): The HTML content as a string.

        Returns:
            List[Dict[str, str]]: List of rows with column headers as keys.
        """
        try:
            soup = BeautifulSoup(html_response, "html.parser")
            table = soup.find("table", id="table-exports")

            if not table:
                print("[ERROR] Table not found in HTML response")
                return []

            # Get table headers
            headers = [th.get_text(strip=True) for th in table.thead.find_all("th")]

            table_data = []
            for row in table.tbody.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) != len(headers):
                    continue  # skip incomplete rows
                row_data = {
                    headers[i]: cells[i].get_text(strip=True)
                    for i in range(len(headers))
                }
                table_data.append(row_data)

            print(f"[INFO] Extracted {len(table_data)} rows from the table")
            return table_data
        except Exception as e:
            print(f"[ERROR] Unexpected error extract_table_data: {e}")

    def extract_transit_pass_numbers(self, html_response):
        """
        Extract all Transit Pass numbers from the HTML response of the Mineral Receipt table.

        Args:
            html_response (str): The HTML content as a string.

        Returns:
            List[str]: A list of Transit Pass numbers.
        """
        try:
            soup = BeautifulSoup(html_response, "html.parser")
            table = soup.find("table", id="table-exports")

            if not table:
                print("[ERROR] Table not found in HTML response")
                return []

            tp_numbers = []
            # Iterate through tbody rows
            for row in table.tbody.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 5:  # 5th column is Transit Pass No.
                    tp_no = cells[4].get_text(strip=True)
                    tp_numbers.append(tp_no)

            print(f"[INFO] Found {len(tp_numbers)} Transit Pass numbers")
            return tp_numbers
        except Exception as e:
            print(f"[ERROR] Failed to extract TP numbers: {e}")
            return []

    def get_cookies(self):
        """Extract cookies from Selenium browser and return as dict"""
        selenium_cookies = self.driver.get_cookies()
        cookie_dict = {cookie["name"]: cookie["value"] for cookie in selenium_cookies}
        return cookie_dict

    def fetch_transit_pass_details(
        self, transit_pass_no, pass_type="TP", vehicle_no=""
    ):
        """
        Call the GetEndUser_ETransitPassDetails endpoint to get details of a transit pass.

        Args:
            transit_pass_no (str): The Transit Pass number, e.g., "CG_EP_NO_0100042/42"
            pass_type (str): Pass type, default "TP"
            vehicle_no (str): Vehicle number, optional

        Returns:
            dict: JSON response containing transit pass details
        """
        try:
            url = "https://userreg.khanij.cgstate.gov.in/VerifyTP/TPVerification/GetEndUser_ETransitPassDetails"

            # Prepare payload
            payload = {
                "TransitPassNo": transit_pass_no,
                "PassType": pass_type,
                "VehicleNo": vehicle_no,
            }

            # Make POST request
            response = requests.post(url, data=payload)

            if response.status_code == 200:
                print(f"[INFO] Successfully fetched details for {transit_pass_no}")
                return response.json()
            else:
                print(
                    f"[ERROR] Failed to fetch details. Status code: {response.status_code}"
                )
                return {}
        except Exception as e:
            print(f"[ERROR] Exception occurred while fetching {transit_pass_no}: {e}")
            return {}

    def save_response_to_file(self, response):
        """
        Save the HTTP response content to a text file named with the date range.
        """
        try:
            if response.status_code != 200:
                print("[ERROR] Failed to fetch data. Status:", response.status_code)
                return

            # Build filename based on date range
            filename = f"MineralReceiptReports_{self.start_date}_to_{self.end_date}.txt"
            filename = filename.replace(":", "-")  # avoid invalid characters

            # Write response text to file
            with open(filename, "w", encoding="utf-8") as f:
                f.write(response.text)

            print(f"[INFO] Response saved to {filename}")
        except Exception as e:
            print(f"[ERROR] Exception occurred while saving response: {e}")
            pass

    def fetch_mineral_receipt_reports(self):
        """Call the protected endpoint with authenticated cookies"""
        try:
            url = f"https://epassapp.khanij.cgstate.gov.in/Epass/MineralReceive/MineralReceiptReports?FromDATE={self.start_date}&ToDATE={self.end_date}&TripsStatus=2&vehicleNumber="

            cookies = self.get_cookies()

            headers = {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Referer": "https://epassapp.khanij.cgstate.gov.in/EPass/MineralReceive/MineralReceiptReports",
            }

            response = requests.get(url, headers=headers, cookies=cookies)

            print("[INFO] Status:", response.status_code)
            return response
        except Exception as e:
            print(
                f"[ERROR] Exception occurred while fetching mineral receipt reports: {e}"
            )
            return None

    def quit(self):
        self.driver.quit()

    def trigger_rcr_road_sap_sync(self):
        try:
            url = (
                "http://172.21.97.33/api/v1/gmr/sync_upload/"
                "sync/coal_journey/rcr_road/sap_sync"
            )

            response = requests.get(url, timeout=30)

            print(f"[INFO] SAP Sync API called | Status: {response.status_code}")

            if response.status_code in (200, 201):
                print("[SUCCESS] SAP sync triggered successfully")
            else:
                print(f"[WARN] SAP sync returned response: {response.text}")

        except Exception as e:
            print(f"[ERROR] Failed to trigger SAP sync API: {e}")

if __name__ == "__main__":
    # Get MongoDB port from command-line arguments
    port = str(sys.argv[1])

    # Set start and end date to 1 days ago (default behavior)
    start_date = end_date = (
        datetime.datetime.today() - datetime.timedelta(days=1)
    ).strftime("%d-%b-%Y")

    # If needed, fixed dates can be used instead
    # start_date = "06-Aug-2025"
    # end_date = "10-Aug-2025"

    # # Initialize the KhanijTPFetcher object with login credentials and date range
    # fetcher = KhanijTPFetcher(
    #     start_date,
    #     end_date,
    #     username="361000003523",
    #     password="Explore@007",
    #     headless=False,
    #     # mongo_port = port
    # )
    fetcher = None

    login = False
    login_attempt = 2
    for attempt in range(1, login_attempt + 1):
        # Initialize the KhanijTPFetcher object with login credentials and date range
        if not fetcher:
            fetcher = KhanijTPFetcher(
                start_date,
                end_date,
                username="36100000352",
                password="Explore@007",
                headless=False,
                # mongo_port = port
            )
        # # every login after 10 secs
        # if attempt > 1:
        #     time.sleep(10)

        # Login to the portal and Fetch Mineral Receipt Reports page
        if fetcher.login():
            login = True
            print(f"[INFO] Login successful. Found 'administrator' elements.")
            break
        else:
            # Close the Selenium driver/browser
            fetcher.quit()
            fetcher = None
            print(f"[WARN] 'administrator' element not found on attempt {attempt}.")
    if login:

        response = fetcher.fetch_mineral_receipt_reports()

        tp_numbers = []
        if response.status_code == 200:
            # Extract Transit Pass numbers from the report HTML
            tp_numbers = fetcher.extract_transit_pass_numbers(response.text)
            # Optionally, extract full table data
            # table = fetcher.extract_table_data(response.text)
            # print(table)
        else:
            print(
                "[ERROR] Failed to fetch data:",
                response.status_code if response else "No response",
            )

        # Loop through each Transit Pass number to fetch detailed data and Save or update the data in MongoDB
        for idx, each_tp_num in enumerate(tp_numbers, start=1):
            pass_details = []

            if tp_numbers:
                pass_details = fetcher.fetch_transit_pass_details(
                    transit_pass_no=each_tp_num
                )

            # print(f"{idx}. {pass_details}")

            fetcher.create_or_update_rcr_road_data(pass_details_list=pass_details)

    # Close the Selenium driver/browser
    fetcher.quit()

    fetcher.trigger_rcr_road_sap_sync()

    print("\n====================================")
    print(" 🎉 Script ran successfully! 🎉")
    print("====================================\n")