FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY billing_job.py .

# do no run as root to avoid risks
RUN useradd --create-home billing 
USER billing 

CMD ["python", "billing_job.py"]