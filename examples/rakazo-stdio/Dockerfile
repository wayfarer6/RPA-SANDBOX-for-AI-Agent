FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 libgl1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/rpa-requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/rpa-requirements.txt
WORKDIR /data
