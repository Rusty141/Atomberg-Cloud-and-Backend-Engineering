import os
import logging
from datetime import datetime, timezone
import boto3

logger = logging.getLogger("lock-notif-click")
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
CLICKS_TABLE = os.environ.get("CLICKS_TABLE", "notification_clicks")
REDIRECT_URL = os.environ.get("CLICK_REDIRECT", "https://example.com/thanks")

table = dynamodb.Table(CLICKS_TABLE)

def app(event, context):
    path_params = event.get("pathParameters") or {}
    notif_id = path_params.get("notification_id")
    if not notif_id:
        logger.warning("Missing notification_id in request")
        return {"statusCode": 400, "body": "missing notification_id"}

    ts = datetime.now(timezone.utc).isoformat()
    try:
        table.put_item(Item={"notification_id": notif_id, "clicked_at": ts})
        logger.info("Recorded click %s @%s", notif_id, ts)
    except Exception as e:
        logger.exception("Failed to insert click record: %s", e)
        return {"statusCode": 302, "headers": {"Location": REDIRECT_URL}}

    return {"statusCode": 302, "headers": {"Location": REDIRECT_URL}}
