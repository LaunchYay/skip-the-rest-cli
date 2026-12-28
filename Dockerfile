FROM python:3.13-alpine
COPY pyproject.toml README.md LICENSE /src/
COPY src /src/src
RUN pip install --no-cache-dir /src && rm -rf /src
USER nobody
ENTRYPOINT ["skip-the-rest"]
