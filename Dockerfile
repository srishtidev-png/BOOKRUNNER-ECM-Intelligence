FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --create-home bookrunner
COPY app.py .
COPY bookrunner ./bookrunner
COPY data ./data
COPY .streamlit/config.toml ./.streamlit/config.toml
USER bookrunner
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read()"
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.headless=true"]

