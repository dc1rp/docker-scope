#!/usr/bin/env python3
from pathlib import Path
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import zlib

from fastapi import HTTPException

PROJECT_ROOT = Path(__file__).resolve().parent


def _load_dotenv(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        return

    for line in dotenv_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(PROJECT_ROOT / ".env")


def _normalize_root_url(value: str) -> str:
    normalized = value.strip() or "/"

    parsed = urlsplit(normalized)
    if parsed.scheme and parsed.netloc:
        normalized = parsed.path or "/"

    if not normalized.startswith("/"):
        normalized = f"/{normalized}"
    if normalized != "/":
        normalized = normalized.rstrip("/")
    return normalized


ROOT_URL = _normalize_root_url(os.getenv("ROOT_URL", "/"))
ROOT_PATH = "" if ROOT_URL == "/" else ROOT_URL
VERSION_FILE = PROJECT_ROOT / "VERSION"

DATA_DIR = PROJECT_ROOT / "data"
DOCKER_SCOPE_JSON = DATA_DIR / "scope.json"
NETWORKS_PUML = DATA_DIR / "docker-networks.puml"
COMPONENTS_PUML = DATA_DIR / "host-component.puml"
PLANTUML_SERVER = os.getenv("PLANTUML_SERVER_URL", "http://docker-scope-plantuml")


def load_version(default: str = "0.1.0") -> str:
    if not VERSION_FILE.exists():
        return default

    raw_value = VERSION_FILE.read_text(encoding="utf-8")
    for line in raw_value.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if "=" in stripped:
            key, value = stripped.split("=", 1)
            if key.strip() == "VERSION":
                parsed = value.strip()
                return parsed or default
            continue

        return stripped

    return default


def _encode_6bit(value: int) -> str:
    if value < 10:
        return chr(48 + value)
    value -= 10
    if value < 26:
        return chr(65 + value)
    value -= 26
    if value < 26:
        return chr(97 + value)
    value -= 26
    if value == 0:
        return "-"
    return "_"


def _append_3bytes(b1: int, b2: int, b3: int) -> str:
    c1 = b1 >> 2
    c2 = ((b1 & 0x3) << 4) | (b2 >> 4)
    c3 = ((b2 & 0xF) << 2) | (b3 >> 6)
    c4 = b3 & 0x3F
    return "".join(_encode_6bit(c) for c in (c1, c2, c3, c4))


def encode_plantuml(text: str) -> str:
    compressed = zlib.compress(text.encode("utf-8"), level=9)
    compressed = compressed[2:-4]

    encoded_parts: list[str] = []
    data_len = len(compressed)

    for index in range(0, data_len, 3):
        b1 = compressed[index]
        b2 = compressed[index + 1] if index + 1 < data_len else 0
        b3 = compressed[index + 2] if index + 2 < data_len else 0
        encoded_parts.append(_append_3bytes(b1, b2, b3))

    return "".join(encoded_parts)


def render_puml(puml_file: Path, output_format: str, expected_content_type: str) -> bytes:
    if not puml_file.exists():
        raise HTTPException(status_code=404, detail=f"Missing file: {puml_file.name}")

    puml_content = puml_file.read_text(encoding="utf-8")
    encoded_puml = encode_plantuml(puml_content)
    render_url = f"{PLANTUML_SERVER}/{output_format}/{encoded_puml}"

    try:
        with urllib.request.urlopen(render_url, timeout=30) as response:
            content_type = response.headers.get("Content-Type", "")
            if expected_content_type not in content_type:
                body = response.read().decode("utf-8", errors="replace")
                raise HTTPException(
                    status_code=500,
                    detail=f"PlantUML server returned unexpected content type: {content_type}. Body: {body}",
                )
            return response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise HTTPException(
            status_code=500,
            detail=f"PlantUML server error ({exc.code}): {body}",
        ) from exc
    except urllib.error.URLError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to reach PlantUML server at {PLANTUML_SERVER}: {exc.reason}",
        ) from exc


def load_scope_data() -> dict:
    if not DOCKER_SCOPE_JSON.exists():
        raise HTTPException(status_code=404, detail=f"Missing file: {DOCKER_SCOPE_JSON.name}")

    try:
        loaded = json.loads(DOCKER_SCOPE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"Invalid JSON in {DOCKER_SCOPE_JSON.name}: {exc}") from exc

    if not isinstance(loaded, dict):
        raise HTTPException(status_code=500, detail=f"Expected a JSON object in {DOCKER_SCOPE_JSON.name}")

    return loaded
