from fastapi import FastAPI, HTTPException, Request
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
from threading import Lock
import mysql.connector
import json

app = FastAPI()
model_lock = Lock()
MODEL_DIR = "fine_tuned_model"

tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForCausalLM.from_pretrained(MODEL_DIR)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

generator = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    device_map="cpu"
)

# -------------------------
# MySQL ayarları
# -------------------------
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "onlineanket",
    "password": "Anket123.",
    "database": "online_anket"
}

def get_poll_questions(poll_id):
    """
    PollId için index -> soruText sözlüğü döner
    """
    db = mysql.connector.connect(**DB_CONFIG)
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT contents FROM polls WHERE Id=%s", (poll_id,))
    row = cursor.fetchone()
    cursor.close()
    db.close()

    if not row:
        return {}
    try:
        contents = json.loads(row["contents"])
        return {str(i): q["questionText"] for i, q in enumerate(contents)}
    except:
        return {}

@app.post("/recommend")
async def recommend(request: Request):
    try:
        data = await request.json()

        poll_id = None
        answers = None

        # Dict formatı ({"PollId": 1, "answers": {...}})
        if isinstance(data, dict):
            poll_id = data.get("PollId")
            answers = data.get("answers")

        # Liste formatı ([{"Question": "...", "Answer": "..."}])
        elif isinstance(data, list):
            poll_id = 1  # Varsayılan / test için, gerekirse frontend'den gönder
            answers = {str(i): item.get("Answer") for i, item in enumerate(data)}

        if not poll_id or not answers:
            raise HTTPException(status_code=400, detail="PollId veya answers eksik")

        questions = get_poll_questions(poll_id)

        # cevapları sorularla eşleştir
        pairs = []
        for key, val in answers.items():
            q_text = questions.get(key, f"Soru-{key}")
            pairs.append(f"{q_text}: {val}")

        input_text = " | ".join(pairs)
        prompt = f"Girdi: {input_text}\nÇıktı:"

        with model_lock:
            generated = generator(
                prompt,
                max_length=len(tokenizer.encode(prompt)) + 80,
                do_sample=True,
                temperature=0.8,
                top_k=50,
                num_return_sequences=1,
                pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id
            )[0]["generated_text"]

        recommendation = generated.split("Çıktı:")[-1].strip()
        return {"recommendation": recommendation}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model çalıştırılırken hata: {e}")
