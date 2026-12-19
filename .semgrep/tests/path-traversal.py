# Fixtures des règles .semgrep/path-traversal.yml (Python).
# `ruleid:` = la ligne suivante doit être signalée. `ok:` = elle ne doit pas l'être.
import os
import shutil
import zipfile
from pathlib import Path, PurePosixPath

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from flask import Flask, request, send_file
from werkzeug.utils import secure_filename

app = FastAPI()
flask_app = Flask(__name__)
ROOT = Path("/srv/data")


@app.get("/files/{name}")
def fastapi_open(name: str):
    # ruleid: request-input-to-filesystem-path
    return open(name, "rb").read()


@app.get("/files2/{name}")
def fastapi_join(name: str):
    # ruleid: request-input-to-filesystem-path
    return FileResponse(os.path.join("/srv/data", name))


@app.get("/files3/{name}")
async def fastapi_path_div(name: str):
    target = ROOT / name
    # ruleid: request-input-to-filesystem-path
    return target.read_text()


@app.post("/upload")
async def fastapi_upload(file: UploadFile = File(...)):
    # ruleid: request-input-to-filesystem-path
    with open(f"/srv/uploads/{file.filename}", "wb") as out:
        out.write(await file.read())


@app.post("/upload2")
async def fastapi_upload_shutil(file: UploadFile = File(...)):
    # ruleid: request-input-to-filesystem-path
    shutil.copy("/tmp/x", os.path.join("/srv/uploads", file.filename))


@app.get("/safe/basename/{name}")
def fastapi_basename(name: str):
    # ok: request-input-to-filesystem-path
    return open(os.path.join("/srv/data", os.path.basename(name)), "rb").read()


@app.get("/safe/pathname/{name}")
def fastapi_path_name(name: str):
    # ok: request-input-to-filesystem-path
    return (ROOT / Path(name).name).read_text()


@app.get("/safe/int/{item_id}")
def fastapi_int(item_id: str):
    # ok: request-input-to-filesystem-path
    return open(f"/srv/data/{int(item_id)}.json").read()


@app.get("/safe/whitelist/{name}")
def fastapi_whitelist(name: str):
    files = {"logo": "/srv/static/logo.png"}
    if name not in files:
        raise ValueError("inconnu")
    # ok: request-input-to-filesystem-path
    return FileResponse(files[name])


@app.get("/safe/ext")
def fastapi_suffix_only(file: UploadFile = File(...)):
    # ok: request-input-to-filesystem-path
    ext = PurePosixPath(file.filename or "").suffix.lower()
    return {"ext": ext}


@app.get("/safe/guard/{name}")
def fastapi_guard(name: str):
    target = (ROOT / name).resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError("hors racine")
    # ok: request-input-to-filesystem-path
    return target.read_text()


@flask_app.route("/dl")
def flask_send_file():
    # ruleid: request-input-to-filesystem-path
    return send_file(request.args.get("f"))


@flask_app.route("/dl2")
def flask_join():
    name = request.args["name"]
    # ruleid: request-input-to-filesystem-path
    return send_file(os.path.join("/srv/data", name))


@flask_app.route("/up", methods=["POST"])
def flask_upload():
    f = request.files["file"]
    # ruleid: request-input-to-filesystem-path
    f.save(os.path.join("/srv/uploads", f.filename))
    return "ok"


@flask_app.route("/up2", methods=["POST"])
def flask_upload_safe():
    f = request.files["file"]
    # ok: request-input-to-filesystem-path
    f.save(os.path.join("/srv/uploads", secure_filename(f.filename)))
    return "ok"


@flask_app.route("/zip", methods=["POST"])
def flask_json_zip():
    body = request.get_json()
    # ruleid: request-input-to-filesystem-path
    return zipfile.ZipFile(body["archive"]).namelist()


def local_script_argv_not_flagged(path: str):
    # ok: request-input-to-filesystem-path
    return open("/etc/hostname").read()


@app.get("/db/{observation_id}")
def fastapi_db_lookup(observation_id: str, db):
    obs = db.get(object, observation_id)
    # ok: request-input-to-filesystem-path
    return FileResponse(ROOT / "images" / obs.image_name)
