#!/usr/bin/env python3
from fastapi import FastAPI

from shared import ROOT_PATH, load_version
from routers import health, networks, components

APP_VERSION = load_version()

app = FastAPI(
    root_path=ROOT_PATH,
    title="docker-scope",
    version=APP_VERSION,
    contact={"name": "dc1rp", "email":"phil@dc1rp.de", "url": "https://github.com/dc1rp/docker-scope"},
    license_info={"name": "MIT", "identifier": "MIT", "url": "https://raw.githubusercontent.com/dc1rp/docker-scope/refs/heads/main/LICENSE"},
)

app.include_router(health.router)
app.include_router(networks.router)
app.include_router(components.router)
