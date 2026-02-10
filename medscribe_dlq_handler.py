import json
import time
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('medscribe-jobs')

def lambda_handler(event, context):
    for record in event.get('Records', []):
        body = json.loads(record['body'])
        job_id = body.get('job_id')

        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

        table.update_item(
            Key={'job_id': job_id},
            UpdateExpression="""
                SET #s = :f,
                    error = :e,
                    failed_at = :now,
                    updated_at = :now
            """,
            ExpressionAttributeNames={'#s': 'status'},
            ExpressionAttributeValues={
                ':f': 'failed',
                ':e': 'Processing failed after 3 attempts',
                ':now': now
            }
        )

        print(f"Job {job_id} marked as failed")
