# Deux images : "neo4j" (la base et ses plugins) et "init" (chargement et analyse des données)

FROM neo4j:5.26.35-community AS neo4j
# Mêmes versions et empreintes que dans installer.py
ADD --chmod=644 --checksum=sha256:10e072f73992224f1159f246c9d6a89da5f3b3434aeffa5be42647edda13a8d8 \
    https://github.com/neo4j/graph-data-science/releases/download/2.13.4/neo4j-graph-data-science-2.13.4.jar \
    /var/lib/neo4j/plugins/
ADD --chmod=644 --checksum=sha256:b620f16fbd4d794f9afb90ada6b1ab5aa04fc7e7ee88dff674e967d80daad50f \
    https://github.com/neo4j/apoc/releases/download/5.26.35/apoc-5.26.35-core.jar \
    /var/lib/neo4j/plugins/

FROM python:3.12-slim AS init
ENV PYTHONUNBUFFERED=1
WORKDIR /bd
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "scripts/initialiser.py"]
