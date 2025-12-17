import json
import uuid
import boto3
from decimal import Decimal

S3_BUCKET = "ai-resume-screener-resumes-zaidabdullah"
TABLE_NAME = "ResumeAnalysis"

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)

def _json_default(o):
    # DynamoDB numbers come back as Decimal in boto3
    if isinstance(o, Decimal):
        # If it's an integer like Decimal('5'), return int(5)
        if o % 1 == 0:
            return int(o)
        # Otherwise float
        return float(o)
    return str(o)

def response(status, body, origin="*"):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Headers": "content-type",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST"
        },
        # ✅ IMPORTANT: allow Decimal serialization
        "body": json.dumps(body, default=_json_default)
    }

def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    path = event.get("rawPath", "")

    # CORS preflight
    if method == "OPTIONS":
        return response(200, {"ok": True})

    # POST /presign
    if method == "POST" and path.endswith("/presign"):
        try:
            body = json.loads(event.get("body") or "{}")
            file_name = body.get("fileName", "resume.pdf")

            ext = ".pdf"
            if "." in file_name:
                ext = "." + file_name.split(".")[-1].lower()

            resume_id = f"{uuid.uuid4()}{ext}"

            upload_url = s3.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": S3_BUCKET,
                    "Key": resume_id,
                    "ContentType": "application/pdf"
                },
                ExpiresIn=300
            )

            return response(200, {"resumeId": resume_id, "uploadUrl": upload_url})

        except Exception as e:
            return response(500, {"error": str(e)})

    # GET /result?resumeId=...
    if method == "GET" and path.endswith("/result"):
        params = event.get("queryStringParameters") or {}
        resume_id = params.get("resumeId")
        if not resume_id:
            return response(400, {"error": "Missing resumeId"})

        try:
            item = table.get_item(Key={"resumeId": resume_id}).get("Item")
            if not item:
                # keep 404 if you want, frontend now handles it
                return response(404, {"status": "PROCESSING", "message": "Result not ready yet"})

            return response(200, {"status": "DONE", "result": item})

        except Exception as e:
            return response(500, {"error": str(e)})

    return response(404, {"error": "Not found"})
