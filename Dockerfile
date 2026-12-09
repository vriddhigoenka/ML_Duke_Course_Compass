# AI-generated deployment preparation. Not built/deployed in the authoring session.
FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/app/models/hf-cache \
    OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false ENABLE_API_EXPLANATIONS=0
RUN useradd --create-home --uid 1000 compass
WORKDIR /app
# CPU wheels avoid bundling unnecessary CUDA runtimes. Availability must be verified at build.
RUN pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=compass:compass src /app/src
COPY --chown=compass:compass data/processed /app/data/processed
COPY --chown=compass:compass data/evaluation/results.json /app/data/evaluation/results.json
COPY --chown=compass:compass data/reranker/experiments/results.json /app/data/reranker/experiments/results.json
COPY --chown=compass:compass models/reranker /app/models/reranker
RUN chown compass:compass /app /app/models
USER compass
RUN python -m src.setup_model
EXPOSE 7860
HEALTHCHECK --interval=30s --start-period=90s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=4)"
CMD ["python", "-m", "src.server", "--host", "0.0.0.0", "--port", "7860"]
