import json
import time
import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("medscribe-jobs")

def mock_llm(transcript):
    # Simulate LLM processing
    time.sleep(2)

    if "FORCE_FAIL" in transcript:
        raise Exception("Simulated LLM failure")

    return {
        "subjective": f"Patient reports: {transcript[:100]}...",
        "objective": "Vitals within normal limits.",
        "assessment": "Requires further evaluation.",
        "plan": "Follow up in 2 weeks."
    }

def lambda_handler(event, context):
    for record in event["Records"]:
        body = json.loads(record["body"])
        job_id = body["job_id"]

        # Fetch job
        resp = table.get_item(Key={"job_id": job_id})
        job = resp.get("Item")

        if not job:
            # Nothing to process → drop message
            continue

        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # Mark as processing
        table.update_item(
            Key={"job_id": job_id},
            UpdateExpression="SET #s = :p, updated_at = :now",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":p": "processing",
                ":now": now
            }
        )

        try:
            # Run mock LLM

            
            result = mock_llm(job["transcript"])

            # Mark as completed
            table.update_item(
                Key={'job_id': job_id},
                UpdateExpression="""
                    SET #s = :c,
                        #r = :r,
                        completed_at = :now,
                        updated_at = :now
                """,
                ExpressionAttributeNames={
                    '#s': 'status',
                    '#r': 'result'
                },
                ExpressionAttributeValues={
                    ':c': 'completed',
                    ':r': result,
                    ':now': now
                }
            )

            print(f"Job {job_id} completed")

        except Exception as e:
            # IMPORTANT: re-raise so SQS retries
            print(f"Job {job_id} failed: {str(e)}")
            raise
