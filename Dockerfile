FROM python:3.13-alpine
COPY pyproject.toml README.md LICENSE /src/
COPY src /src/src
# The command needs only Python itself: newest system packages in, and pip out once it has done its work.
RUN apk upgrade --no-cache \
 && pip install --no-cache-dir /src \
 && rm -rf /src \
 && pip uninstall -y setuptools wheel \
 && python -m pip uninstall -y pip
USER nobody
ENTRYPOINT ["skip-the-rest"]
