FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 7860
# un seul worker : les compteurs en mémoire doivent rester cohérents
CMD ["gunicorn", "-b", "0.0.0.0:7860", "--workers", "1", "--threads", "8", "--timeout", "60", "app:app"]
