FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

ENV PYTHONPATH=/app
EXPOSE 8000

# --forwarded-allow-ips=*: request.client.host passa a vir do
# X-Forwarded-For (UvicornWorker propaga o setting). Seguro porque a
# API só é alcançável dentro da rede Docker e o nginx REESCREVE o XFF
# com $remote_addr (não appenda valores do cliente) — ver nginx.conf.
# Sem isto, todos os anónimos partilhavam o rate limit do IP do nginx.
CMD ["gunicorn", "main:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "3", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "30", \
     "--forwarded-allow-ips", "*", \
     "--access-logfile", "-"]
