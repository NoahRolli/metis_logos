FROM python:3.13-slim

# Apply the OS security patches Debian already ships (Trivy finding 02.12.).
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# No root inside the container: ground rule from the SecurityOps part.
RUN useradd --create-home --uid 1000 appuser
WORKDIR /srv

COPY requirements.txt .
# pip is only needed at build time. Removing it afterwards also removes its
# bundled helper packages, which Trivy flagged (msgpack, urllib3, setuptools).
RUN pip install --no-cache-dir -r requirements.txt \
 && pip uninstall -y pip setuptools wheel

COPY app ./app

USER appuser

# The platform dictates the port; locally the default applies.
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
