import base64
import io
import os
import runpy
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(ROOT, "client_hunter_source.zip.b64")
EXTRACTED = os.path.join(ROOT, "_client_hunter_source")

with open(ARCHIVE, "rb") as f:
    archive_bytes = base64.b64decode(f.read())

os.makedirs(EXTRACTED, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
    zf.extractall(EXTRACTED)

app_path = os.path.join(EXTRACTED, "ai_freelance_client_hunter", "app.py")
runpy.run_path(app_path, run_name="__main__")
