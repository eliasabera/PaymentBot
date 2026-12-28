
from paddleocr import PaddleOCR
import json

# Initialize OCR once when the application starts
ocr = PaddleOCR(
    lang="en",
    enable_mkldnn=False
)


def extract_text(image_path):

    results = ocr.predict(image_path)

    extracted_text = []

    for result in results:

        data = result.json

        if callable(data):
            data = data()

        if isinstance(data, str):
            data = json.loads(data)

        if not isinstance(data, dict):
            continue

        res = data.get("res", data)

        for item in res.get("rec_texts", []):

            if isinstance(item, str) and item.strip():
                extracted_text.append(item.strip())

    return "\n".join(extracted_text)
