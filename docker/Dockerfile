FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p static/uploads

RUN chmod +x docker/entrypoint.sh

EXPOSE 5000

CMD ["./docker/entrypoint.sh"]
