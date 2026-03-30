from models.detector import detector
from models.volume import estimator
from database import FOOD_DATA
import cv2

def predict_food_info(image_path):

    img = cv2.imread(image_path)
    if img is None:
        return {"error": "Cannot read image"}

    h, w, _ = img.shape

    results = detector(img)

    outputs = []

    for box, label in results:
        x1, y1, x2, y2 = box

        # 🔥 Ước lượng gram thật
        estimated_weight = estimator.estimate(
            (x1, y1, x2, y2), w, h, label
        )

        # 🔥 Lấy từ dataset
        food_info = FOOD_DATA.get(label.lower(), None)

        if food_info:
            multiplier = estimated_weight / 100

            outputs.append({
                "food_name": label,
                "weight_grams": estimated_weight,
                "calories": round(food_info['calories'] * multiplier, 1),
                "protein": round(food_info['protein'] * multiplier, 1),
                "carbs": round(food_info['carbs'] * multiplier, 1),
                "fat": round(food_info['fat'] * multiplier, 1)
            })

    if not outputs:
        return {"error": "Food not found"}

    return outputs