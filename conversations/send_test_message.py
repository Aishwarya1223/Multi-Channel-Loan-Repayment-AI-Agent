import os
import requests
from dotenv import load_dotenv

load_dotenv()
import os, certifi
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID")
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")

url = f"https://graph.facebook.com/v20.0/{META_PHONE_NUMBER_ID}/messages"

# HTTP headers
headers = {
    "Authorization": f"Bearer {META_ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

# Message body
payload = {
    "messaging_product": "whatsapp",
    "to": "+919739285149",
    "type": "text",
    "text": {"body": "Hello from Python via Meta Cloud API!"}
}

# Send request
response = requests.post(url, headers=headers, json=payload)
r = requests.get(
    f"https://graph.facebook.com/v20.0/{META_PHONE_NUMBER_ID}",
    params={"fields":"id,display_phone_number,status"},
    headers={"Authorization": f"Bearer {META_ACCESS_TOKEN}"}
)
print(r.status_code, r.text)

print("Status Code:", response.status_code)
print("Response:", response.text)