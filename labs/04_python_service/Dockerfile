FROM python:3.14.11-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193

ENV PYTHONUNBUFFERED=1

# The base image is rebuilt less often than Alpine publishes fixes.
RUN apk upgrade --no-cache

# Dependencies come first: they change less often than the program, so a change in app.py does not install them again.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --root-user-action=ignore --require-hashes --only-binary=:all: -r /tmp/requirements.txt \
    && pip uninstall --yes --root-user-action=ignore pip

WORKDIR /app
COPY app.py .

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=2s --start-period=20s --start-interval=1s \
    CMD wget -q -O - http://127.0.0.1:8000/ | grep -q "<option>Warsaw</option>"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
