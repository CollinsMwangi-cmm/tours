# payments/utils.py
import requests
import base64
import os
from datetime import datetime
from dotenv import load_dotenv
from django.conf import settings

load_dotenv()

class MpesaClient:
    """Client for interacting with Safaricom's M-Pesa Daraja API."""
    def __init__(self):
        self.consumer_key = os.getenv('MPESA_CONSUMER_KEY')
        self.consumer_secret = os.getenv('MPESA_CONSUMER_SECRET')
        self.passkey = os.getenv('MPESA_PASSKEY')
        self.shortcode = os.getenv('MPESA_SHORTCODE')
        self.callback_url = os.getenv('CALLBACK_URL')
        self.base_url = "https://sandbox.safaricom.co.ke"

    def _get_access_token(self):
        """Get OAuth2 access token from Safaricom."""
        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        response = requests.get(url, auth=(self.consumer_key, self.consumer_secret))
        return response.json().get('access_token')

    def _generate_password(self):
        """Generate password for STK Push request."""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password_str = f"{self.shortcode}{self.passkey}{timestamp}"
        return base64.b64encode(password_str.encode()).decode(), timestamp

    def stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate an STK Push to a customer's phone."""
        token = self._get_access_token()
        password, timestamp = self._generate_password()
        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"

        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone_number,
            "PartyB": self.shortcode,
            "PhoneNumber": phone_number,
            "CallBackURL": self.callback_url,
            "AccountReference": account_reference,
            "TransactionDesc": transaction_desc
        }
        response = requests.post(url, json=payload, headers=headers)
        return response.json()