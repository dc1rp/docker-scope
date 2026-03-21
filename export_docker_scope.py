#!/usr/bin/env python3
import json
import socket
import shutil
import subprocess
import sys
from pathlib import Path


def run_command(command: list[str]) -> str:
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def extract_network_scope(networks: list[dict]) -> list[dict[str, str]]:
    reduced: list[dict[str, str]] = []

    for network in networks:
        name = str(network.get("Name", "")).strip()
        if not name:
            continue

        cidr = ""
        ipam = network.get("IPAM") or {}
        configs = ipam.get("Config") or []
        if isinstance(configs, list) and configs:
            subnet = configs[0].get("Subnet")
            if subnet:
                cidr = str(subnet).strip()

        reduced.append({"name": name, "cidr": cidr})

    return reduced


def build_compose_service_map() -> dict[str, str]:
    """Returns {container_name: service_name} by querying docker compose ls + ps."""
    service_map: dict[str, str] = {}

    try:
        projects_output = run_command(["docker", "compose", "ls", "--format", "json"])
        projects = json.loads(projects_output)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return service_map

    for project in projects:
        if not isinstance(project, dict):
            continue
        config_files = str(project.get("ConfigFiles", "")).strip()
        if not config_files:
            continue

        compose_args: list[str] = []
        for config_file in config_files.split(","):
            config_file = config_file.strip()
            if config_file:
                compose_args += ["-f", config_file]

        try:
            ps_output = run_command(["docker", "compose"] + compose_args + ["ps", "--format", "json"])
        except subprocess.CalledProcessError:
            continue

        for line in ps_output.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict):
                continue
            container_name = str(entry.get("Name", "")).strip()
            service_name = str(entry.get("Service", "")).strip()
            if container_name and service_name:
                service_map[container_name] = service_name

    return service_map


def extract_container_scope(containers: list[dict], service_map: dict[str, str]) -> list[dict[str, str]]:
    reduced: list[dict[str, str]] = []

    for container in containers:
        container_name = str(container.get("Name", "")).strip().lstrip("/")
        if not container_name:
            continue

        service = service_map.get(container_name, "")

        network_settings = container.get("NetworkSettings") or {}
        networks = network_settings.get("Networks") or {}
        if not isinstance(networks, dict):
            continue

        for network_name, network_info in networks.items():
            if not network_name or not isinstance(network_info, dict):
                continue

            ip_address = str(network_info.get("IPAddress", "")).strip()
            if not ip_address:
                continue

            state = container.get("State") or {}
            health = state.get("Health") or {}
            status = str(health.get("Status", "")).strip().lower()

            reduced.append(
                {
                    "container_name": container_name,
                    "service": service,
                    "ip_address": ip_address,
                    "network": str(network_name),
                    "status": status,
                }
            )

    return reduced


def resolve_host_info() -> tuple[str, str]:
    hostname = socket.gethostname().strip() or "unknown"
    ip = "unknown"

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            resolved_ip = sock.getsockname()[0].strip()
            if resolved_ip:
                ip = resolved_ip
    except OSError:
        try:
            resolved_ip = socket.gethostbyname(hostname).strip()
            if resolved_ip and resolved_ip != "127.0.0.1":
                ip = resolved_ip
        except OSError:
            pass

    return hostname, ip


def main() -> int:
    project_root = Path(__file__).resolve().parent
    output_path = project_root / "data" / "docker-scope.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if shutil.which("docker") is None:
        print("Error: Docker CLI not found in PATH.", file=sys.stderr)
        return 1

    try:
        network_ids_output = run_command(["docker", "network", "ls", "-q"])
        network_ids = [line.strip() for line in network_ids_output.splitlines() if line.strip()]

        if not network_ids:
            networks = []
        else:
            networks_output = run_command(["docker", "network", "inspect", *network_ids])
            networks = json.loads(networks_output)

        container_ids_output = run_command(["docker", "ps", "-aq"])
        container_ids = [line.strip() for line in container_ids_output.splitlines() if line.strip()]

        if not container_ids:
            containers = []
        else:
            containers_output = run_command(["docker", "inspect", *container_ids])
            containers = json.loads(containers_output)

        reduced_networks = extract_network_scope(networks)
        service_map = build_compose_service_map()
        reduced_containers = extract_container_scope(containers, service_map)
        hostname, ip = resolve_host_info()

        output_payload = {
            "hostname": hostname,
            "ip": ip,
            "networks": reduced_networks,
            "container": reduced_containers,
        }
        output_path.write_text(json.dumps(output_payload, indent=4) + "\n", encoding="utf-8")
        print(f"Docker scope saved to: {output_path}")
        return 0
    except subprocess.CalledProcessError as error:
        print(error.stderr.strip() or str(error), file=sys.stderr)
        return error.returncode or 1
    except json.JSONDecodeError as error:
        print(f"Failed to parse Docker output as JSON: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
