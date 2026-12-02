FROM docker:29.10.1-cli AS docker_cli

FROM python:3.11-slim-bookworm
LABEL org.opencontainers.image.source="https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent" \
      org.opencontainers.image.title="RPA Sandbox MCP" \
      org.opencontainers.image.description="RPA Sandbox private Unix socket to MCP STDIO adapter"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /opt/rpa/requirements.txt
RUN python -m pip install --no-cache-dir -r /opt/rpa/requirements.txt
COPY --from=docker_cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker_cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/

COPY integrations/rpa-mcp/*.py sample-rpa/gui_recorder-v7.py sample-rpa/apple_vision.py sample-rpa/apple_vision.swift /bundle/server/
COPY integrations/rpa-mcp/skills/ /bundle/skills/
COPY test_environment/Container/ubuntu/Containerfile test_environment/Container/ubuntu/Containerfile.macos test_environment/Container/ubuntu/compose.yml test_environment/Container/ubuntu/start-desktop.sh test_environment/Container/ubuntu/workstation-wallpaper.svg test_environment/Container/ubuntu/rpa-glycin-bwrap /bundle/server/sandbox/
COPY examples/rakazo-stdio/setup/mcp-socket.py /opt/rpa/mcp-socket.py
COPY LICENSE THIRD_PARTY_NOTICES.md /opt/rpa/
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 1000:1000
ENTRYPOINT ["python3", "/opt/rpa/mcp-socket.py"]
