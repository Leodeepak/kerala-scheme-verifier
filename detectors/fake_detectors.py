import os
import re
import json
import pandas as pd
from urllib.parse import urlparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# Load dataset and train lightweight ML model on startup
CSV_PATH = os.path.join("data", "scam_dataset.csv")
JSON_PATH = os.path.join("data", "kerala_schemes.json")

vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
model = LogisticRegression()
is_trained = False

if os.path.exists(CSV_PATH):
    df = pd.read_csv(CSV_PATH).dropna()
    if len(df) >= 10:
        X = vectorizer.fit_transform(df["text"].astype(str))
        y = df["label"].astype(int)
        model.fit(X, y)
        is_trained = True

TRUSTED_SUFFIXES = (".kerala.gov.in", ".nic.in", ".gov.in", "kswcfc.org")
SUSPICIOUS_TLDS = (".xyz", ".top", ".site", ".online", ".club", ".click", ".co", ".bit.ly", "tinyurl.com")

def extract_urls(text: str) -> list:
    return re.findall(r"https?://[^\s]+|www\.[^\s]+", text.lower())

def find_matching_official_url(text: str) -> str:
    if not os.path.exists(JSON_PATH):
        return "https://kerala.gov.in/"
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        schemes = json.load(f)
    text_lower = text.lower()
    for scheme in schemes:
        if scheme.get("name", "").lower() in text_lower:
            return scheme.get("official_url", "https://kerala.gov.in/")
    return "https://kerala.gov.in/"

def check_scheme_authenticity(text: str) -> dict:
    urls = extract_urls(text)
    reasons = []
    risk_score = 15

    # 1. URL Domain Verification
    for url in urls:
        parsed = urlparse(url if url.startswith("http") else "http://" + url)
        domain = parsed.netloc
        if any(domain.endswith(tld) or tld in domain for tld in SUSPICIOUS_TLDS):
            risk_score = max(risk_score, 92)
            reasons.append(f"Suspicious non-government domain detected ({domain}).")
        elif not any(domain.endswith(trusted) for trusted in TRUSTED_SUFFIXES):
            risk_score = max(risk_score, 78)
            reasons.append(f"Unverified domain ({domain}); official Kerala portals end in .kerala.gov.in or .nic.in.")
        else:
            risk_score = min(risk_score, 10)
            reasons.append(f"Verified official government domain ({domain}).")

    # 2. ML Text Classification
    if is_trained:
        vec = vectorizer.transform([text])
        fake_prob = int(model.predict_proba(vec)[0][1] * 100)
        risk_score = max(risk_score, fake_prob) if not any(
            urlparse(u if u.startswith("http") else "http://" + u).netloc.endswith(TRUSTED_SUFFIXES) for u in urls
        ) else risk_score
        if fake_prob >= 65:
            reasons.append(f"Message wording matches known scam patterns ({fake_prob}% ML confidence).")

    # 3. Keyword Red Flags (Fallback / Reinforcement)
    scam_keywords = ["registration fee", "processing fee", "pay rs", "upi", "otp", "share to 10", "urgent", "last chance"]
    matched_kw = [kw for kw in scam_keywords if kw in text.lower()]
    if matched_kw:
        risk_score = max(risk_score, 85)
        reasons.append(f"Contains high-risk scam triggers: {', '.join(matched_kw)}.")

    is_fake = risk_score >= 60
    if not reasons:
        reasons.append("No obvious scam indicators found, but always verify on official Kerala portals.")

    return {
        "is_fake": is_fake,
        "risk_score": risk_score,
        "reason": " ".join(reasons),
        "official_url": find_matching_official_url(text)
    }

def check_scheme_image(image_bytes: bytes) -> dict:
    try:
        import easyocr
        reader = easyocr.Reader(["en"], gpu=False)
        results = reader.readtext(image_bytes, detail=0)
        extracted_text = " ".join(results).strip()
        if not extracted_text:
            return {
                "is_fake": True,
                "risk_score": 70,
                "reason": "Could not read clear text from the uploaded image. Treat unverified posters with caution.",
                "official_url": "https://factcheck.kerala.gov.in/"
            }
        result = check_scheme_authenticity(extracted_text)
        result["reason"] = f"[Extracted Text: \"{extracted_text[:120]}...\"] " + result["reason"]
        return result
    except ImportError:
        return {
            "is_fake": True,
            "risk_score": 75,
            "reason": "EasyOCR is not installed yet (run: pip install easyocr).",
            "official_url": "https://factcheck.kerala.gov.in/"
        }