import requests
import json
import base64
from flask.sessions import SecureCookieSessionInterface

from flask import Flask
with open('.secret_key', 'rb') as f: key = f.read()
app = Flask(__name__)
app.secret_key = key
si = SecureCookieSessionInterface()
serializer = si.get_signing_serializer(app)
cookie_val = serializer.dumps({'url': 'https://localhost:8443', 'username': 'admin', 'password': 'admin'})

headers = {'Cookie': 'session=' + cookie_val}

print("Pinging /api/inventory/sensors")
r1 = requests.get('http://127.0.0.1:5000/api/inventory/sensors', headers=headers)
print("HTTP:", r1.status_code)
print(r1.text[:2000])

print("\nPinging /api/inventory/dbms")
r2 = requests.get('http://127.0.0.1:5000/api/inventory/dbms', headers=headers)
print("HTTP:", r2.status_code)
print(r2.text[:2000])
