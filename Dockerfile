FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# system deps (opsiyonel ama faydalı)
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# torch CPU ayrı kur
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# diğer paketler
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# kod + eğitilmiş model
COPY . .

# (Eğer container içinde eğitmek istiyorsan) aşağıdakileri aç:
# RUN python prepare_dataset.py && python train.py

CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
