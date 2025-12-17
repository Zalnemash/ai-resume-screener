import json
import boto3
import urllib.parse
import re

# =============================
# AWS Clients
# =============================
textract = boto3.client("textract")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("ResumeAnalysis")

# =============================
# Simple Job Profiles (specific)
# =============================
JOB_PROFILES = {
    "Computer / Embedded Engineering": [
        "embedded", "microcontroller", "arm", "cortex",
        "verilog", "fpga", "quartus", "keil",
        "assembly", "arduino", "pcb", "gpio", "uart"
    ],

    "Computer Science / Software": [
        "python", "java", "c++", "javascript",
        "algorithms", "data structures",
        "oop", "database", "sql", "api",
        "git", "backend", "frontend"
    ],

    "Civil Engineering": [
        "autocad", "revit", "structural", "concrete",
        "steel", "surveying", "construction", "foundation",
        "site", "estimation"
    ],

    "Business / Management": [
        "management", "strategy", "operations", "leadership",
        "analysis", "planning", "project management",
        "stakeholders", "kpi"
    ],

    "Finance / Accounting": [
        "finance", "accounting", "budget", "financial analysis",
        "excel", "forecasting", "audit", "tax", "balance sheet"
    ],

    "Marketing": [
        "marketing", "seo", "content", "branding",
        "social media", "campaign", "analytics", "ads"
    ],

    "Languages / Humanities": [
        "translation", "linguistics", "writing", "editing",
        "research", "communication", "literature", "proofreading"
    ]
}

# =============================
# Broad Categories (weighted)
# =============================
CATEGORIES = {
    "Technology / IT": {
        "python": 2, "java": 2, "sql": 2, "javascript": 2, "c++": 2,
        "aws": 2, "azure": 2, "linux": 2, "git": 2,
        "api": 1, "database": 1, "cloud": 1, "network": 1,
        "security": 1, "docker": 1, "kubernetes": 1
    },

    "Embedded / Computer Engineering": {
        "embedded": 2, "microcontroller": 2, "arm": 2, "cortex": 2,
        "keil": 2, "fpga": 2, "verilog": 2, "quartus": 2,
        "assembly": 2, "arduino": 1, "pcb": 1
    },

    "Business / Management / Finance": {
        "management": 2, "leadership": 2, "operations": 2,
        "strategy": 2, "finance": 2, "accounting": 2,
        "budget": 2, "project management": 2,
        "kpi": 1, "excel": 1
    },

    "Civil / Engineering": {
        "civil": 2, "construction": 2, "autocad": 2,
        "structural": 2, "concrete": 2, "steel": 1,
        "foundation": 1, "surveying": 1
    },

    "Marketing / Sales": {
        "marketing": 2, "seo": 2, "campaign": 1,
        "branding": 1, "social media": 2,
        "sales": 2, "customer": 1
    },

    "Education / Language": {
        "teaching": 2, "training": 1, "translation": 2,
        "writing": 2, "communication": 1, "research": 1
    }
}

# =============================
# Helper Functions
# =============================
def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text

def extract_text_from_s3(bucket: str, key: str) -> str:
    response = textract.detect_document_text(
        Document={"S3Object": {"Bucket": bucket, "Name": key}}
    )
    lines = []
    for block in response.get("Blocks", []):
        if block.get("BlockType") == "LINE":
            lines.append(block.get("Text", ""))
    return " ".join(lines)

def pick_best_job(resume_text: str):
    text = normalize_text(resume_text)

    best_job = "General"
    best_matched = []
    best_missing = []
    best_score = -1

    for job, keywords in JOB_PROFILES.items():
        matched = [k for k in keywords if k in text]
        missing = [k for k in keywords if k not in text]

        if len(matched) > best_score:
            best_score = len(matched)
            best_job = job
            best_matched = matched
            best_missing = missing

    return best_job, best_matched, best_missing

def analyze_categories(text: str, top_missing: int = 10):
    t = normalize_text(text)

    best_category = "General"
    best_score = 0
    best_matched = []
    best_missing = []

    for category, kw_map in CATEGORIES.items():
        total_weight = sum(kw_map.values())
        matched = []
        missing = []
        matched_weight = 0

        for kw, weight in kw_map.items():
            if kw in t:
                matched.append(kw)
                matched_weight += weight
            else:
                missing.append(kw)

        score = int((matched_weight / max(1, total_weight)) * 100)

        if score > best_score:
            best_score = score
            best_category = category
            best_matched = matched
            best_missing = missing

    if best_score >= 65:
        feedback = f"Strong match for {best_category}."
    elif best_score >= 35:
        feedback = f"Moderate match for {best_category}. Add more role-specific skills."
    else:
        feedback = "Low match. Resume lacks clear role-specific keywords."

    return best_category, best_score, best_matched, best_missing[:top_missing], feedback

# =============================
# Lambda Handler
# =============================
def lambda_handler(event, context):
    print("Event:", json.dumps(event))

    record = event["Records"][0]
    bucket_name = record["s3"]["bucket"]["name"]
    object_key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

    raw_text = extract_text_from_s3(bucket_name, object_key)
    print("Extracted text length:", len(raw_text))

    # Broad category (weighted)
    category, score, matched, missing, feedback = analyze_categories(raw_text)

    # Specific profile
    best_job, job_matched, job_missing = pick_best_job(raw_text)

    job_type = best_job if best_job != "General" else category

    table.put_item(
        Item={
            "resumeId": object_key,
            "jobType": job_type,
            "matchScore": score,
            "matchedKeywords": matched,
            "missingKeywords": missing,
            "feedback": feedback,
            "broadCategory": category,
            "specificProfile": best_job,
            "profileMatched": job_matched[:25],
            "profileMissing": job_missing[:10],
            "rawText": raw_text[:4000]
        }
    )

    return {
        "statusCode": 200,
        "body": f"Analyzed {object_key} as {job_type} ({score}%)"
    }
