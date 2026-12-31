FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent.py job_tracker.py tracing.py server.py app.py ./
COPY demo_docs ./docs

CMD ["sh", "-c", "uvicorn server:app --host 127.0.0.1 --port 8000 & streamlit run app.py --server.port ${PORT:-8501} --server.address 0.0.0.0 --server.headless true"]