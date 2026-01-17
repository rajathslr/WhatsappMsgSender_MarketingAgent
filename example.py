import os
import time
import pandas as pd
import csv
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

class WhatsAppBulkMessenger:
    def __init__(self, chromedriver_path, excel_path):
        self.chromedriver_path = chromedriver_path
        self.excel_path = excel_path
        self.driver = None
        self.wait = None
        self.results = []
        
    def setup_driver(self):
        """Initialize Chrome WebDriver"""
        service = Service(self.chromedriver_path)
        options = webdriver.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.maximize_window()
        self.wait = WebDriverWait(self.driver, 15)  # Reduced from 20 to 15
        
    def login_whatsapp(self):
        """Open WhatsApp Web and wait for QR scan"""
        print("🌐 Opening WhatsApp Web...")
        self.driver.get("https://web.whatsapp.com")
        input("📱 Scan the QR code and press Enter to continue...")
        
        # Wait for WhatsApp to fully load
        try:
            self.wait.until(EC.presence_of_element_located(
                (By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')
            ))
            print("✅ WhatsApp Web loaded successfully!\n")
            time.sleep(1)  # Reduced from 2 to 1
        except TimeoutException:
            print("❌ Failed to load WhatsApp Web. Please check your connection.")
            raise
    
    def clear_search_box(self):
        """Properly clear the search box by selecting all and deleting"""
        try:
            search_box = self.driver.find_element(By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')
            search_box.click()
            time.sleep(0.3)  # Reduced from 0.5
            
            # Select all text and delete (works cross-platform)
            search_box.send_keys(Keys.CONTROL + "a")  # Windows/Linux
            search_box.send_keys(Keys.BACK_SPACE)
            time.sleep(0.2)  # Reduced from 0.3
            
            # Fallback: Try multiple times if text remains
            for _ in range(3):
                if search_box.text.strip() == "":
                    break
                search_box.send_keys(Keys.CONTROL + "a")
                search_box.send_keys(Keys.BACK_SPACE)
                time.sleep(0.15)  # Reduced from 0.2
            
            return search_box
        except Exception as e:
            print(f"⚠️ Error clearing search box: {e}")
            return None
    
    def search_contact(self, phone):
        """Search for contact by phone number"""
        try:
            search_box = self.clear_search_box()
            if not search_box:
                return False
            
            # Type phone number slowly for better reliability
            for char in str(phone):
                search_box.send_keys(char)
                time.sleep(0.03)  # Reduced from 0.05
            
            time.sleep(1)  # Reduced from 1.5 - Wait for search results
            
            # Press Enter to select first result
            search_box.send_keys(Keys.ENTER)
            time.sleep(1)  # Reduced from 1.5
            
            return True
        except Exception as e:
            print(f"❌ Search failed: {e}")
            return False
    
    def check_whatsapp_exists(self, phone):
        """Check if contact has WhatsApp installed"""
        try:
            time.sleep(1)  # Reduced from 1.5
            
            # Method 1: Check if chat window opened successfully
            try:
                chat_header = self.driver.find_element(
                    By.XPATH, '//header[@data-testid="conversation-header"]'
                )
                # If header exists, contact has WhatsApp
                print(f"✅ Contact {phone} has WhatsApp")
                return True
            except NoSuchElementException:
                pass
            
            # Method 2: Check for "not on WhatsApp" message
            try:
                no_whatsapp_msg = self.driver.find_element(
                    By.XPATH, '//*[contains(text(), "isn\'t on WhatsApp") or contains(text(), "not using WhatsApp") or contains(text(), "Phone number shared via url is invalid")]'
                )
                print(f"❌ Contact {phone} is NOT on WhatsApp")
                return False
            except NoSuchElementException:
                pass
            
            # Method 3: Check if message input box exists (means valid WhatsApp contact)
            try:
                msg_box = self.driver.find_element(
                    By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'
                )
                if msg_box:
                    print(f"✅ Contact {phone} has WhatsApp")
                    return True
            except NoSuchElementException:
                pass
            
            # Method 4: Check for invalid number alert
            try:
                invalid_alert = self.driver.find_element(
                    By.XPATH, '//*[contains(text(), "Phone number shared") or contains(text(), "invalid")]'
                )
                print(f"❌ Invalid number: {phone}")
                return False
            except NoSuchElementException:
                pass
            
            # Default: If we can't determine, assume contact exists
            print(f"⚠️ Unable to verify {phone} - Attempting to send anyway")
            return True
            
        except Exception as e:
            print(f"⚠️ Verification error for {phone}: {e}")
            return True  # Proceed anyway if verification fails
    
    def send_message(self, message):
        """Send text message"""
        try:
            # Wait for message input box
            msg_box = self.wait.until(EC.presence_of_element_located(
                (By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')
            ))
            
            # Handle multiline messages
            lines = message.split('\n')
            for i, line in enumerate(lines):
                msg_box.send_keys(line)
                if i < len(lines) - 1:
                    msg_box.send_keys(Keys.SHIFT + Keys.ENTER)
            
            time.sleep(0.3)  # Reduced from 0.5
            msg_box.send_keys(Keys.ENTER)
            time.sleep(0.8)  # Reduced from 1
            return True
        except Exception as e:
            print(f"❌ Failed to send message: {e}")
            return False
    
    def send_image(self, image_path):
        """Attach and send image"""
        try:
            if not os.path.exists(image_path):
                print(f"⚠️ Image not found: {image_path}")
                return False
            
            # Convert to absolute path
            abs_image_path = os.path.abspath(image_path)
            
            # Click attach button
            attach_btn = self.wait.until(EC.element_to_be_clickable(
                (By.XPATH, '//div[@title="Attach" or @aria-label="Attach"]')
            ))
            attach_btn.click()
            time.sleep(0.8)  # Reduced from 1
            
            # Find and send to image input
            image_input = self.wait.until(EC.presence_of_element_located(
                (By.XPATH, '//input[@accept="image/*,video/mp4,video/3gpp,video/quicktime"]')
            ))
            image_input.send_keys(abs_image_path)
            print("📎 Image attached, waiting for preview...")
            time.sleep(2)  # Reduced from 3 - Wait for image to upload and preview to load
            
            # Multiple methods to find and click send button
            send_clicked = False
            
            # Method 1: Try data-icon="send"
            try:
                send_btn = self.wait.until(EC.element_to_be_clickable(
                    (By.XPATH, '//span[@data-icon="send"]')
                ))
                send_btn.click()
                send_clicked = True
                print("✅ Send button clicked (method 1)")
            except:
                pass
            
            # Method 2: Try data-testid="send"
            if not send_clicked:
                try:
                    send_btn = self.driver.find_element(
                        By.XPATH, '//div[@data-testid="send" or @aria-label="Send"]'
                    )
                    send_btn.click()
                    send_clicked = True
                    print("✅ Send button clicked (method 2)")
                except:
                    pass
            
            # Method 3: Try finding button in footer with send icon
            if not send_clicked:
                try:
                    send_btn = self.driver.find_element(
                        By.XPATH, '//footer//button[.//span[@data-icon="send"]]'
                    )
                    send_btn.click()
                    send_clicked = True
                    print("✅ Send button clicked (method 3)")
                except:
                    pass
            
            # Method 4: Press Enter key as fallback
            if not send_clicked:
                try:
                    caption_box = self.driver.find_element(
                        By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'
                    )
                    caption_box.send_keys(Keys.ENTER)
                    send_clicked = True
                    print("✅ Sent via Enter key (method 4)")
                except:
                    pass
            
            if not send_clicked:
                print("❌ Could not find send button!")
                return False
            
            time.sleep(1.5)  # Reduced from 2.5 - Wait for image to send
            return True
            
        except Exception as e:
            print(f"❌ Failed to send image: {e}")
            return False
    
    def process_contacts(self):
        """Main processing loop"""
        try:
            df = pd.read_excel(self.excel_path)
            print(f"📋 Loaded {len(df)} contacts from Excel\n")
            
            for index, row in df.iterrows():
                contact_name = row.get('Name', 'Unknown')
                phone = str(row['Phone']).strip()
                message = str(row['Message'])
                image_path = str(row.get('ImagePath', '')).strip()
                opt_in = str(row.get('OptIn', 'Yes')).strip().lower()
                
                print(f"\n{'='*60}")
                print(f"📞 Processing {index + 1}/{len(df)}: {contact_name} ({phone})")
                
                # Skip if not opted in
                if opt_in not in ['yes', 'y', '1', 'true']:
                    print("⏭️ Skipped - Not opted in")
                    self.log_result(phone, contact_name, "Skipped", "Not opted in")
                    continue
                
                # Search for contact
                if not self.search_contact(phone):
                    print(f"❌ Failed to search for {phone}")
                    self.log_result(phone, contact_name, "Failed", "Search failed")
                    continue
                
                # Check if contact has WhatsApp
                if not self.check_whatsapp_exists(phone):
                    print(f"❌ {phone} does not have WhatsApp")
                    self.log_result(phone, contact_name, "Not on WhatsApp", "Contact not using WhatsApp")
                    continue
                
                # Send message
                message_sent = self.send_message(message)
                if not message_sent:
                    print(f"❌ Failed to send message to {phone}")
                    self.log_result(phone, contact_name, "Failed", "Message send failed")
                    continue
                
                print(f"✅ Message sent to {phone}")
                
                # Send image if provided
                image_sent = False
                if image_path and image_path.lower() not in ['nan', 'none', '']:
                    image_sent = self.send_image(image_path)
                    if image_sent:
                        print(f"✅ Image sent to {phone}")
                
                # Log success
                status = "Image Sent" if image_sent else "Sent"
                self.log_result(phone, contact_name, status, "Success")
                
                # Wait between messages to avoid detection
                time.sleep(2)  # Reduced from 3
                
        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
            raise
    
    def log_result(self, phone, name, status, notes):
        """Log result for CSV report"""
        self.results.append({
            'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'Name': name,
            'Phone': phone,
            'Status': status,
            'Notes': notes
        })
    
    def save_report(self, output_path='whatsapp_report.csv'):
        """Save results to CSV"""
        try:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                if self.results:
                    writer = csv.DictWriter(f, fieldnames=self.results[0].keys())
                    writer.writeheader()
                    writer.writerows(self.results)
            print(f"\n📊 Report saved to: {output_path}")
        except Exception as e:
            print(f"⚠️ Failed to save report: {e}")
    
    def cleanup(self):
        """Close browser and save report"""
        self.save_report()
        if self.driver:
            self.driver.quit()
        print("\n🎉 Process completed!")


# ============= MAIN EXECUTION =============
if __name__ == "__main__":
    # Configuration
    CHROMEDRIVER_PATH = r"C:\WhatsappAddProject\chromedriver.exe"
    EXCEL_PATH = "contacts.xlsx"
    
    # Initialize messenger
    messenger = WhatsAppBulkMessenger(CHROMEDRIVER_PATH, EXCEL_PATH)
    
    try:
        # Setup and login
        messenger.setup_driver()
        messenger.login_whatsapp()
        
        # Process all contacts
        messenger.process_contacts()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Process interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        messenger.cleanup()