# main.py
from PIL.ImageFile import ImageFile
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import shutil
import os
from typing import List
from PIL import Image
from collections import Counter

from database import FOOD_DATA
from models.detector import detector
from models.volume import estimator

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return f.read()
    
def preprocess(image_path):
    img: ImageFile = Image.open(image_path)
    img = img.resize((640, 640))
    new_path = "temp_resized.jpg"
    img.save(new_path)
    return new_path


class ScanResult(BaseModel):
    detected_items: List[str]
    total_gram: float
    total_calories: float
    total_protein: float
    total_carbs: float
    total_fat: float

@app.post("/scan-food", response_model=ScanResult)
async def scan_food(file: UploadFile = File(...)):
    temp_file = f"temp_{file.filename}"
    
    with open(temp_file, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # Lấy kích thước ảnh
        with Image.open(temp_file) as img:
            img_width, img_height = img.size

        # Detect
        raw_items = detector.predict(temp_file)

        if not raw_items:
            raise HTTPException(status_code=404, detail="Không tìm thấy món ăn nào.")

        food_names = []
        total_calo = 0
        total_protein = 0
        total_carb = 0
        total_fat = 0
        total_gram = 0

        for item in raw_items:
            food_name = item[0]
            box_coords = item[1]

            if food_name in FOOD_DATA:
                gram = estimator.estimate(box_coords, img_width, img_height)

                total_gram += gram
                ratio = gram / 100.0

                data = FOOD_DATA[food_name]
                total_calo += data["calories"] * ratio
                total_protein += data["protein"] * ratio
                total_carb += data["carbs"] * ratio
                total_fat += data["fat"] * ratio

                food_names.append(food_name)

        # 🔥 GỘP MÓN TRÙNG NHAU
        counts = Counter(food_names)

        # format đẹp hơn (không hiện x1)
        formatted_items = [
            f"{food} x{count}" if count > 1 else food
            for food, count in counts.items()
        ]

        return ScanResult(
            detected_items=formatted_items,
            total_gram=round(total_gram, 1),
            total_calories=round(total_calo, 1),
            total_protein=round(total_protein, 1),
            total_carbs=round(total_carb, 1),
            total_fat=round(total_fat, 1)
        )

    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)


if __name__ == "__main__":
    import uvicorn
    import webbrowser
    import time
    import threading

    def open_browser():
        time.sleep(2)
        webbrowser.open("http://localhost:8000")

    thread = threading.Thread(target=open_browser, daemon=True)
    thread.start()

    uvicorn.run(app, host="127.0.0.1", port=8000)