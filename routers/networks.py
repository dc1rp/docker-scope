import re

from fastapi import APIRouter
from fastapi.responses import Response

from shared import DATA_DIR, NETWORKS_PUML, load_scope_data, render_puml

router = APIRouter()


def _build_networks_puml(scope: dict) -> str:
    host = scope.get("host")
    hostname = ""
    host_ip = ""
    if isinstance(host, dict):
        hostname = str(host.get("hostname", "")).strip()
        host_ip = str(host.get("ip", "")).strip()

    networks = scope.get("networks")

    if not isinstance(networks, list):
        networks = []

    title = "Docker Networks"
    if hostname and host_ip:
        title = f"{hostname}\\n{host_ip}"
    elif hostname:
        title = hostname
    elif host_ip:
        title = host_ip

    lines: list[str] = [
        "@startnwdiag",
        f"title {title}",
        "nwdiag {",
        "",
    ]

    for network_index, network in enumerate(networks, start=1):
        if not isinstance(network, dict):
            continue

        network_name = str(network.get("Name", "")).strip()
        if not network_name:
            continue

        cidr = str(network.get("IPv4", "")).strip()
        network_alias_base = re.sub(r"[^a-zA-Z0-9_]", "_", network_name).strip("_")
        if not network_alias_base:
            network_alias_base = f"network_{network_index}"
        if network_alias_base[0].isdigit():
            network_alias_base = f"_{network_alias_base}"
        network_alias = f"net_{network_alias_base}_{network_index}"

        network_containers = network.get("container")
        if not isinstance(network_containers, list):
            network_containers = []

        if not network_containers:
            continue

        lines.append(f"  network {network_alias} {{")
        lines.append(f'    description = "{network_name}";')
        if cidr:
            lines.append(f'    address = "{cidr}";')

        for container in network_containers:
            if not isinstance(container, dict):
                continue

            container_name = str(container.get("name", "")).strip()
            ip_address = str(container.get("IPv4", "")).strip()
            status = str(container.get("status", "")).strip().lower()
            if not container_name:
                continue

            container_alias = re.sub(r"[^a-zA-Z0-9_]", "_", container_name)

            if status == "healthy":
                color_attr = ', color = "#90EE90"'
            elif status == "unhealthy":
                color_attr = ', color = "#FF7F7F"'
            elif status == "starting":
                color_attr = ', color = "#FFD966"'
            else:
                color_attr = ""

            if ip_address:
                lines.append(
                    f'    {container_alias} [description = "{container_name}", address = "{ip_address}"{color_attr}];'
                )
            else:
                lines.append(f'    {container_alias} [description = "{container_name}"{color_attr}];')

        lines.append("  }")
        lines.append("")

    lines.append("}")
    lines.append("@endnwdiag")
    return "\n".join(lines) + "\n"


def _refresh() -> None:
    scope = load_scope_data()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    NETWORKS_PUML.write_text(_build_networks_puml(scope), encoding="utf-8")


@router.get("/networks/png", tags=["networks"])
def get_networks_png() -> Response:
    _refresh()
    png_bytes = render_puml(NETWORKS_PUML, "png", "image/png")
    return Response(content=png_bytes, media_type="image/png")


@router.get("/networks/svg", tags=["networks"])
def get_networks_svg() -> Response:
    _refresh()
    svg_bytes = render_puml(NETWORKS_PUML, "svg", "image/svg+xml")
    return Response(content=svg_bytes, media_type="image/svg+xml")


@router.get("/networks/puml", tags=["networks"])
def get_networks_puml() -> Response:
    _refresh()
    puml_content = NETWORKS_PUML.read_text(encoding="utf-8")
    return Response(content=puml_content, media_type="text/plain; charset=utf-8")
