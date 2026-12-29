FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY mcp_dubai-*.whl ./
RUN python -m pip install --no-cache-dir --only-binary=:all: ./mcp_dubai-*.whl \
    fastmcp==3.4.14 mcp==1.30.0 uvicorn==0.54.0 starlette==1.10.0 tzdata
COPY setup_agent/ setup_agent/
USER 65532:65532
RUN python -c "from setup_agent.server import app; from setup_agent.companion import build_zip; assert build_zip()"
EXPOSE 8080
CMD ["python","-m","uvicorn","setup_agent.server:app","--host","0.0.0.0","--port","8080","--workers","1","--lifespan","on","--no-proxy-headers","--no-access-log"]
