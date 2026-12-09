# Preparation only: this image has not been built or deployed.
# Build from the project root: docker build -f deploy/v2/Dockerfile -t compass-v2 .
FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/app/models/hf-cache \
    OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false ENABLE_API_EXPLANATIONS=0
RUN useradd --create-home --uid 1000 compass
WORKDIR /app
RUN pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt requirements-v2.txt /app/
RUN pip install --no-cache-dir -r requirements-v2.txt
COPY --chown=compass:compass src /app/src
COPY --chown=compass:compass config/v2 /app/config/v2
COPY --chown=compass:compass config/v4 /app/config/v4
COPY --chown=compass:compass data/v3 /app/data/v3
COPY --chown=compass:compass data/processed /app/data/processed
COPY --chown=compass:compass data/evaluation /app/data/evaluation
COPY --chown=compass:compass data/reranker /app/data/reranker
COPY --chown=compass:compass models/model_manifest.json /app/models/model_manifest.json
COPY --chown=compass:compass models/v3 /app/models/v3
COPY --chown=compass:compass models/v4 /app/models/v4
COPY --chown=compass:compass models/reranker /app/models/reranker
COPY --chown=compass:compass models/lecture_baseline /app/models/lecture_baseline
RUN chown compass:compass /app /app/models
USER compass
RUN python -m src.setup_model && python -m src.compass_v2.retrieval
EXPOSE 7860
HEALTHCHECK --interval=30s --start-period=90s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=4)"
CMD ["python", "-m", "src.compass_v2.server", "--host", "0.0.0.0", "--port", "7860"]
