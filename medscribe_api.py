import json
import boto3
import uuid
import time

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("medscribe-jobs")

sqs = boto3.client("sqs")
QUEUE_URL = "https://sqs.eu-north-1.amazonaws.com/483259567975/medscribe-job-queue"

def lambda_handler(event, context):
    method = event["requestContext"]["http"]["method"]
    path = event["requestContext"]["http"]["path"]

    # POST /jobs
    if method == "POST" and path.endswith("/jobs"):
        body = json.loads(event.get("body", "{}"))
        transcript = body.get("transcript", "").strip()

        job_id = f"job_{uuid.uuid4().hex}"
        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

        table.put_item(
            Item={
                "job_id": job_id,
                "status": "pending",
                "transcript": transcript,
                "created_at": now,
                "updated_at": now
            }
        )

        sqs.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps({"job_id": job_id})
        )

        return {
            "statusCode": 202,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "job_id": job_id,
                "status": "pending"
            })
        }

    if method == "GET" and path.endswith("/jobs"):
        resp = table.scan(Limit=20)
        items = resp.get("Items", [])

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(items)
        }

    # GET /jobs/{job_id}
    if method == "GET" and "/jobs/" in path:
        job_id = path.split("/")[-1]

        resp = table.get_item(Key={"job_id": job_id})
        item = resp.get("Item")

        if not item:
            return {
                "statusCode": 404,
                "body": json.dumps({"error": "Job not found"})
            }

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(item)
        }

    return {
        "statusCode": 404,
        "body": json.dumps({"error": "Route not found"})
    }
