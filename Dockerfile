FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HERITAGE_INSTANCE=/var/lib/heritage HERITAGE_DATABASE=/var/lib/heritage/heritage.db \
    HERITAGE_INDEX_FILE=/var/lib/heritage/public-search.json.gz HERITAGE_MEDIA_ROOT=/var/lib/heritage/media
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 archive && useradd --uid 10001 --gid 10001 --no-create-home archive \
    && install -d -o archive -g archive /var/lib/heritage
COPY app.py config.py db.py wsgi.py ./
COPY algorithms ./algorithms
COPY routes ./routes
COPY services ./services
COPY scripts ./scripts
COPY utils ./utils
COPY sql ./sql
COPY static ./static
COPY templates ./templates
COPY data/samples/media ./data/samples/media
USER archive
EXPOSE 5000
VOLUME ["/var/lib/heritage"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3).close()"]
CMD ["python","wsgi.py","--host","0.0.0.0","--port","5000"]
