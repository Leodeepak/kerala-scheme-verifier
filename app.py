from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel

# --- SWAP THESE TWO LINES ONCE YOUR TEAMMATES PUSH THEIR CODE ---
# from detectors.fake_detectors import check_scheme_authenticity, check_scheme_image
# from eligibility.eligibility_checker import find_eligible_schemes
# -----------------------------------------------------------------

app = FastAPI(title="Kerala Govt Scheme Verifier & Eligibility Finder")


# --- TEMPORARY DUMMY FUNCTIONS (Delete this block once teammates push) ---
def check_scheme_authenticity(text: str) -> dict:
    is_suspicious = any(
        word in text.lower()
        for word in ["fee", "upi", "otp", ".xyz", ".top", "bit.ly"]
    )
    return {
        "is_fake": is_suspicious,
        "risk_score": 88 if is_suspicious else 12,
        "reason": (
            "Detected suspicious payment/link pattern (Dummy check)."
            if is_suspicious
            else "Looks consistent with official Kerala portals (Dummy check)."
        ),
        "official_url": "https://kerala.gov.in/",
    }


def check_scheme_image(image_bytes: bytes) -> dict:
    return {
        "is_fake": True,
        "risk_score": 75,
        "reason": f"Received image ({len(image_bytes)} bytes). OCR module will plug in here.",
        "official_url": "https://factcheck.kerala.gov.in/",
    }


def find_eligible_schemes(
    age: int, income: int, ration_card: str, category: str
) -> list:
    return [
        {
            "name": "LIFE Mission Housing Scheme (Sample)",
            "benefit": "Financial assistance up to Rs. 4,00,000",
            "official_url": "https://lifemission.kerala.gov.in/",
        },
        {
            "name": "Karunya Arogya Suraksha Padhathi - KASP (Sample)",
            "benefit": "Health insurance up to Rs. 5,00,000 per year",
            "official_url": "https://sha.kerala.gov.in/",
        },
    ]


# -------------------------------------------------------------------------


class VerifyRequest(BaseModel):
    text: str


class EligibilityRequest(BaseModel):
    age: int
    income: int
    ration_card: str
    category: str


@app.get("/")
def serve_home():
    return FileResponse("frontend/index.html")


@app.post("/verify")
def verify_text(req: VerifyRequest):
    return check_scheme_authenticity(req.text)


@app.post("/verify-image")
async def verify_image(file: UploadFile = File(...)):
    image_bytes = await file.read()
    return check_scheme_image(image_bytes)


@app.post("/eligibility")
def check_eligibility(req: EligibilityRequest):
    return {
        "schemes": find_eligible_schemes(
            req.age, req.income, req.ration_card, req.category
        )
    }