FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py rag.py agent.py evals.py chain.py gateway.py supervisor.py .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
