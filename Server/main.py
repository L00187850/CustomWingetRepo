"""
REQUIRED INSTALLATIONS:
pip install fastapi uvicorn PyYAML python-multipart
"""

import os
import shutil
import hashlib
import yaml
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
import uvicorn

app = FastAPI()
templates = Jinja2Templates(directory="templates")

BASE_DIR = r"C:\CustomWinGet\Packages"
if not os.path.exists(BASE_DIR): os.makedirs(BASE_DIR)

def get_file_hash(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def get_repo_data(repo_id):
    repo_path = os.path.join(BASE_DIR, repo_id)
    if not os.path.exists(repo_path): return {}
    structure = {}
    for pkg_name in os.listdir(repo_path):
        pkg_path = os.path.join(repo_path, pkg_name)
        if os.path.isdir(pkg_path):
            meta_file = os.path.join(pkg_path, "metadata.yaml")
            meta = yaml.safe_load(open(meta_file)) if os.path.exists(meta_file) else {"name": pkg_name}
            versions = [v for v in os.listdir(pkg_path) if os.path.isdir(os.path.join(pkg_path, v))]
            structure[pkg_name] = {"meta": meta, "versions": sorted(versions, reverse=True)}
    return structure

@app.get("/", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    repos = [d for d in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, d))]
    return templates.TemplateResponse(request, "index.html", {"repos": repos})

@app.post("/create-repo")
async def create_repo(name: str = Form(...)):
    os.makedirs(os.path.join(BASE_DIR, name), exist_ok=True)
    return RedirectResponse(url="/", status_code=303)

@app.get("/repo/{repo_id}", response_class=HTMLResponse)
async def view_repo(request: Request, repo_id: str):
    return templates.TemplateResponse(request, "details.html", {"repo_id": repo_id, "packages": get_repo_data(repo_id)})

@app.get("/repo/{repo_id}/{pkg_name}/{version}/manifest")
async def get_manifest(repo_id: str, pkg_name: str, version: str):
    path = os.path.join(BASE_DIR, repo_id, pkg_name, version, "manifest.yaml")
    return {"content": yaml.safe_load(open(path))} if os.path.exists(path) else {"content": {}}

@app.get("/repo/{repo_id}/{pkg_name}/{version}/download-manifest")
async def download_manifest(repo_id: str, pkg_name: str, version: str):
    path = os.path.join(BASE_DIR, repo_id, pkg_name, version, "manifest.yaml")
    return FileResponse(path, media_type='application/x-yaml', filename="manifest.yaml")

@app.post("/repo/{repo_id}/{pkg_name}/{version}/update-manifest")
async def update_manifest(repo_id: str, pkg_name: str, version: str, 
                          PackageIdentifier: str = Form(...), PackageVersion: str = Form(...), 
                          InstallerSha256: str = Form(...), InstallerUrl: str = Form(""),
                          Architecture: str = Form(""), Scope: str = Form(""), 
                          InstallerType: str = Form(""), Locale: str = Form(""), 
                          SilentSwitch: str = Form(""), LogSwitch: str = Form("")):
    path = os.path.join(BASE_DIR, repo_id, pkg_name, version, "manifest.yaml")
    
    with open(path, 'r') as f:
        data = yaml.safe_load(f)
    
    data.update({
        "PackageIdentifier": PackageIdentifier,
        "PackageVersion": PackageVersion
    })
    
    if "Installers" in data and len(data["Installers"]) > 0:
        data["Installers"][0].update({
            "InstallerSha256": InstallerSha256,
            "InstallerUrl": InstallerUrl,
            "Architecture": Architecture,
            "Scope": Scope,
            "InstallerType": InstallerType,
            "Locale": Locale
        })
    
    data["InstallerSwitches"] = {"Silent": SilentSwitch, "Log": LogSwitch}
    
    with open(path, 'w') as f:
        yaml.dump(data, f)
    return RedirectResponse(url=f"/repo/{repo_id}", status_code=303)

@app.post("/create-package/{repo_id}")
async def create_package(repo_id: str, name: str = Form(...), publisher: str = Form(...)):
    pkg_path = os.path.join(BASE_DIR, repo_id, name)
    os.makedirs(pkg_path, exist_ok=True)
    with open(os.path.join(pkg_path, "metadata.yaml"), "w") as f: yaml.dump({"name": name, "publisher": publisher}, f)
    return RedirectResponse(url=f"/repo/{repo_id}", status_code=303)

@app.post("/add-version/{repo_id}/{pkg_name}")
async def add_version(repo_id: str, pkg_name: str, version: str = Form(...), file: UploadFile = File(...)):
    pkg_path = os.path.join(BASE_DIR, repo_id, pkg_name, version)
    os.makedirs(pkg_path, exist_ok=True)
    save_path = os.path.join(pkg_path, file.filename)
    with open(save_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    manifest = {"PackageIdentifier": pkg_name, "PackageVersion": version, "Installers": [{"InstallerSha256": get_file_hash(save_path)}]}
    with open(os.path.join(pkg_path, "manifest.yaml"), "w") as f: yaml.dump(manifest, f)
    return RedirectResponse(url=f"/repo/{repo_id}", status_code=303)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3000)