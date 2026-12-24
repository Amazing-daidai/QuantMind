"""核对实际容器状态和宿主机端口绑定，避免只看 Compose 声明。"""

import json
import subprocess

ids = subprocess.check_output(["docker", "compose", "ps", "-q"], text=True).split()
containers = json.loads(subprocess.check_output(["docker", "inspect", *ids]))
services = {c["Config"]["Labels"]["com.docker.compose.service"]: c for c in containers}
assert set(services) == {"app", "postgres", "worker"}
assert services["app"]["Image"] == services["worker"]["Image"]
for name, container in services.items():
    assert container["State"]["Running"], name
    ports = container["HostConfig"]["PortBindings"] or {}
    expected = {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8000"}]} if name == "app" else {}
    assert ports == expected, (name, ports)
    print(name, ports)
