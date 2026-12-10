# MongoDB connection check

From the project root, install the backend dependencies into the same Python
interpreter selected in VS Code. For this workspace's Python 3.14:

```powershell
py -3.14 -m pip install -r requirements.txt
```

Set `MONGODB_URI` in PowerShell without committing it to source control, then start the API.
Replace the username and password placeholders with your current Atlas credentials; do not
leave angle brackets in the URI. The cluster hostname shown in the supplied guide is
`cluster0.174prf0.mongodb.net`.

```powershell
$env:MONGODB_URI = "mongodb+srv://<username>:<password>@cluster0.174prf0.mongodb.net/?retryWrites=true&w=majority"
py -3.14 -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/ping-db`. A successful
connection returns HTTP 200 and `{"ok": true, "message": "Connection established"}`.
Connection errors return HTTP 503.

Run the unit tests with:

```powershell
py -3.14 -m unittest discover -v
```

The MongoDB password appears in the supplied installation guide. Rotate that credential
before using it outside this local connectivity check.
