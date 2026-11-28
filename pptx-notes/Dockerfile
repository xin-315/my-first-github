ARG PYTHON_IMAGE=python:3.11-slim
FROM ${PYTHON_IMAGE}
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TIKTOKEN_CACHE_DIR=/opt/tokenizers
COPY requirements.txt .
ARG PIP_INDEX_URL=https://pypi.org/simple/
RUN pip install --no-cache-dir --timeout 60 -r requirements.txt
COPY . .
RUN if [ -d .build-tokenizers ]; then mkdir -p "$TIKTOKEN_CACHE_DIR" && cp .build-tokenizers/* "$TIKTOKEN_CACHE_DIR"/ && rm -r .build-tokenizers; fi
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base'); tiktoken.get_encoding('o200k_base')"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
