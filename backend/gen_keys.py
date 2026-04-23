import base64

with open("server_priv.pem", "rb") as f:
    b64 = base64.b64encode(f.read()).decode()
    print(b64)