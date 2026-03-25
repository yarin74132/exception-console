import requests
import configparser
import xml.etree.ElementTree as ET

config = configparser.ConfigParser()
config.read('config.ini')

url = config.get('server', 'url', fallback='https://localhost:8443').rstrip('/')
user = config.get('api', 'username', fallback='admin')
password = config.get('api', 'password', fallback='admin')
verify_ssl = config.getboolean('app', 'verify_ssl', fallback=False)
import ssl
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

class UnsafeLegacyAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.options |= ssl.OP_LEGACY_SERVER_CONNECT
        try:
            ctx.minimum_version = ssl.TLSVersion.TLSv1
            ctx.set_ciphers('ALL:@SECLEVEL=0')
        except Exception:
            try:
                ctx.set_ciphers('DEFAULT')
                ctx.options &= ~ssl.OP_NO_TLSv1
                ctx.options &= ~ssl.OP_NO_TLSv1_1
            except Exception:
                pass
        kwargs['ssl_context'] = ctx
        return super(UnsafeLegacyAdapter, self).init_poolmanager(*args, **kwargs)

api_session = requests.Session()
api_session.mount("https://", UnsafeLegacyAdapter())

auth = (user, password)


print("--- FETCHING SENSORS ---")
r_s = api_session.get(f"{url}/xmlapi.svc", params={'service': 'sensor', 'HH$pageSize': 500}, auth=auth, verify=verify_ssl)
if r_s.status_code == 200:
    print(r_s.text)
else:
    print("Error:", r_s.status_code, r_s.text)

print("\n--- FETCHING DBMS ---")
r_d = api_session.get(f"{url}/xmlapi.svc", params={'service': 'database', 'HH$pageSize': 500}, auth=auth, verify=verify_ssl)
if r_d.status_code == 200:
    print(r_d.text)
else:
    print("Error:", r_d.status_code, r_d.text)
