import re

from fastapi import APIRouter
from fastapi.responses import Response

from shared import COMPONENTS_PUML, DATA_DIR, load_scope_data, render_puml

router = APIRouter()


def _build_components_puml(scope: dict) -> str:
    host = scope.get("host")
    if isinstance(host, dict):
        hostname = str(host.get("hostname", "")).strip() or "unknown-host"
        host_ip = str(host.get("ip", "")).strip() or "n/a"
    else:
        hostname = "unknown-host"
        host_ip = "n/a"

    services = scope.get("services")
    if not isinstance(services, list):
        services = []

    lines = [
        "@startuml",
        f'node "<<server>>\\n{hostname}\\n{host_ip}" as Host {{',
    ]

    service_index = 1
    component_index = 1
    for service in services:
        if not isinstance(service, dict):
            continue

        service_name = str(service.get("name", "")).strip()
        if not service_name:
            continue

        service_alias_base = re.sub(r"[^a-zA-Z0-9_]", "_", service_name).strip("_")
        if not service_alias_base:
            service_alias_base = f"service_{service_index}"
        if service_alias_base[0].isdigit():
            service_alias_base = f"_{service_alias_base}"
        service_alias = f"svc_{service_alias_base}_{service_index}"
        service_index += 1

        lines.append(f'  artifact "<<service>>\\n{service_name}" as {service_alias} {{')

        service_containers = service.get("container")
        if not isinstance(service_containers, list):
            service_containers = []

        for container in service_containers:
            if not isinstance(container, dict):
                continue

            container_name = str(container.get("name", "")).strip()
            status = str(container.get("status", "")).strip().lower()
            if not container_name:
                continue

            component_alias = re.sub(r"[^a-zA-Z0-9_]", "_", container_name)
            component_index += 1

            if status == "healthy":
                component_color = " #90EE90"
            elif status == "starting":
                component_color = " #FFD966"
            elif status == "unhealthy":
                component_color = " #FF7F7F"
            else:
                component_color = " #D3D3D3"

            component_label = f"<<container>>\\n{container_name}"
            lines.append(f'    component "{component_label}" as {component_alias}{component_color}')
        lines.append("  }")

    lines.extend([
        "}",
        "@enduml",
    ])

    return "\n".join(lines) + "\n"


def _refresh() -> None:
    scope = load_scope_data()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    COMPONENTS_PUML.write_text(_build_components_puml(scope), encoding="utf-8")


@router.get("/components/png", tags=["components"])
def get_components_png() -> Response:
    _refresh()
    png_bytes = render_puml(COMPONENTS_PUML, "png", "image/png")
    return Response(content=png_bytes, media_type="image/png")


@router.get("/components/svg", tags=["components"])
def get_components_svg() -> Response:
    _refresh()
    svg_bytes = render_puml(COMPONENTS_PUML, "svg", "image/svg+xml")
    return Response(content=svg_bytes, media_type="image/svg+xml")


@router.get("/components/puml", tags=["components"])
def get_components_puml() -> Response:
    _refresh()
    puml_content = COMPONENTS_PUML.read_text(encoding="utf-8")
    return Response(content=puml_content, media_type="text/plain; charset=utf-8")
