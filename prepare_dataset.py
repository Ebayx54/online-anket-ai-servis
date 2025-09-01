import mysql.connector
import json
import os
import itertools
import random

DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "onlineanket",
    "password": "Anket123.",
    "database": "online_anket"
}

OUTPUT_FILE = "dataset.txt"
JSON_FILE = "anket.json"

# -------------------------
# Tavsiye üretimi (tek metin)
# -------------------------
def create_recommendation_text(all_answers):
    sentences = []
    for item in all_answers:
        q = item.get('Question', '').lower()
        a = str(item.get('Answer', 'bilinmiyor')).lower()
        if "cinsiyet" in q:
            sentences.append(f"{a} olmanız yaşam tarzınızı etkileyebilir")
        elif "yaş" in q:
            sentences.append(f"{a} yaş aralığınız için yaşam biçiminizi gözden geçirebilirsiniz")
        elif "eğitim" in q:
            sentences.append(f"Eğitim seviyeniz ({a}) ile kendinizi geliştirmeye devam edebilirsiniz")
        elif "gelir" in q:
            sentences.append(f"Gelir seviyeniz ({a}) yaşam planlarınızı etkileyebilir")
        elif "boş zaman" in q or "aktivite" in q:
            sentences.append(f"Boş zamanlarınızda {a} yapmak size faydalı olabilir")
        elif "uyku" in q:
            if "5" in a or "6" in a:
                sentences.append("Daha düzenli ve yeterli uyku almaya çalışın")
            else:
                sentences.append("Uyku düzeninizi sürdürmeye devam edin")
        elif "egzersiz" in q:
            if any(x in a for x in ["0", "1", "2"]):
                sentences.append("Haftada birkaç gün egzersiz yapmayı artırabilirsiniz")
            else:
                sentences.append("Egzersiz alışkanlığınızı sürdürün")
        elif "beslenme" in q:
            if "iyi" in a or "çok iyi" in a:
                sentences.append("Sağlıklı beslenme alışkanlığınızı devam ettirin")
            else:
                sentences.append("Beslenme düzeninizi gözden geçirebilirsiniz")
        elif "sigara" in q or "alkol" in q:
            if "ikisi de" in a or "hayır" in a:
                sentences.append("Alışkanlıklarınıza dikkat etmeye devam edin")
            else:
                sentences.append("Sigara veya alkol kullanımını azaltmayı düşünebilirsiniz")
        else:
            sentences.append(f"{item.get('Question', '')} hakkında düşünmeye devam edebilirsiniz")
    return ". ".join(sentences) + "."

# -------------------------
# JSON/DB nested list düzleştirme
# -------------------------
def flatten_answers(lst):
    flat = []
    for a in lst:
        if isinstance(a, list):
            flat.extend(flatten_answers(a))
        elif isinstance(a, dict):
            flat.append(a)
    return flat

# -------------------------
# Dataset oluşturma
# -------------------------
def build_dataset():
    all_surveys = []

    # JSON verilerini oku
    if os.path.exists(JSON_FILE):
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            try:
                json_data = json.load(f)
            except Exception as e:
                print(f"[!] JSON parse hatası: {e}")
                json_data = []

        for survey in json_data:
            flat_survey = flatten_answers(survey)
            if flat_survey:
                all_surveys.append(flat_survey)

    # Veritabanı verilerini ekle
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT SelectedOption FROM pollanswers")
        rows = cursor.fetchall()
        cursor.close()
        db.close()

        for row in rows:
            try:
                answers_all = json.loads(row["SelectedOption"])
            except:
                continue
            if isinstance(answers_all[0], list):
                for ans_list in answers_all:
                    flat_survey = flatten_answers(ans_list)
                    if flat_survey:
                        all_surveys.append(flat_survey)
            else:
                flat_survey = flatten_answers(answers_all)
                if flat_survey:
                    all_surveys.append(flat_survey)
    except Exception as e:
        print(f"[!] Veritabanı okunamadı: {e}")

    # Agresif veri çoğaltma: farklı kombinasyonlar
    lines = []
    if not all_surveys:
        print("[!] Dataset için veri yok.")
        return

    for _ in range(500):
        selected_surveys = random.sample(all_surveys, min(len(all_surveys), random.randint(1, 3)))
        combined = list(itertools.chain.from_iterable(selected_surveys))
        if not combined:
            continue
        input_text = " | ".join(f"{item.get('Question', 'Bilinmeyen Soru')}: {item.get('Answer', 'bilinmiyor')}" for item in combined)
        output_text = create_recommendation_text(combined)
        lines.append(f"Girdi: {input_text}\nÇıktı: {output_text}\n")

    # dataset.txt yaz
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line.strip() + "\n")

    print(f"✔ dataset.txt oluşturuldu. Toplam örnek sayısı: {len(lines)}")

if __name__ == "__main__":
    build_dataset()
