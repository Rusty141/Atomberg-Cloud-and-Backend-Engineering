import os
import json
import uuid
import logging
import time
from datetime import datetime, timedelta, timezone

import boto3
import requests
from boto3.dynamodb.conditions import Key
from urllib3.util import Retry
from requests.adapters import HTTPAdapter

# Config
FCM_SSM_PARAM = os.environ.get("FCM_SSM_PARAM", "/atomberg/fcm_server_key")
LOCKS_TABLE = os.environ.get("LOCKS_TABLE", "locks")
USERS_TABLE = os.environ.get("USERS_TABLE", "lock_user_mapping")
CLICKS_TABLE = os.environ.get("CLICKS_TABLE", "notification_clicks")
STATS_TABLE = os.environ.get("STATS_TABLE", "notification_campaign_stats")
API_HOST = os.environ.get("API_HOST", "")
FCM_TIMEOUT = float(os.environ.get("FCM_TIMEOUT", "8"))

logger = logging.getLogger("lock-notif-main")
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
ssm = boto3.client("ssm")

locks_table = dynamodb.Table(LOCKS_TABLE)
users_table = dynamodb.Table(USERS_TABLE)
clicks_table = dynamodb.Table(CLICKS_TABLE)
stats_table = dynamodb.Table(STATS_TABLE)

session = requests.Session()
retries = Retry(total=3,
                backoff_factor=0.6,
                status_forcelist=(429, 500, 502, 503, 504),
                allowed_methods=frozenset(['GET', 'POST']))
adapter = HTTPAdapter(max_retries=retries)
session.mount("https://", adapter)
session.mount("http://", adapter)

def get_fcm_key():
    resp = ssm.get_parameter(Name=FCM_SSM_PARAM, WithDecryption=True)
    return resp["Parameter"]["Value"]

def send_fcm_with_retry(fcm_key: str, token: str, notif_id: str, lock_id: str) -> dict:
    url = "https://fcm.googleapis.com/fcm/send"
    payload = {
        "to": token,
        "notification": {
            "title": "Battery Check Reminder 🔋",
            "body": "Your lock battery hasn't been checked in a while.",
            "click_action": f"https://{API_HOST}/notification/click/{notif_id}"
        },
        "data": {"lock_id": lock_id, "notification_id": notif_id}
    }
    headers = {"Authorization": f"key={fcm_key}", "Content-Type": "application/json"}
    resp = session.post(url, json=payload, headers=headers, timeout=FCM_TIMEOUT)
    resp.raise_for_status()
    return resp.json()

def scan_table_paginated(table, **scan_kwargs):
    exclusive_start_key = None
    while True:
        if exclusive_start_key:
            scan_kwargs["ExclusiveStartKey"] = exclusive_start_key
        resp = table.scan(**scan_kwargs)
        for item in resp.get("Items", []):
            yield item
        exclusive_start_key = resp.get("LastEvaluatedKey")
        if not exclusive_start_key:
            break

def handler(event, context):
    start_time = datetime.now(timezone.utc)
    logger.info("Starting lock-notif job at %s", start_time.isoformat())

    threshold_ms = int((start_time - timedelta(days=30)).timestamp() * 1000)

    fcm_key = get_fcm_key()
    notifications_sent = 0
    failures = 0

    for lock in scan_table_paginated(locks_table, ProjectionExpression="lock_id, battery_last_checked_timestamp"):
        lock_id = lock.get("lock_id")
        last_checked = int(lock.get("battery_last_checked_timestamp", 0))
        if last_checked >= threshold_ms:
            continue

        try:
            resp = users_table.query(KeyConditionExpression=Key("lock_id").eq(lock_id))
            users = resp.get("Items", [])
        except Exception as e:
            logger.exception("Failed to query users for lock %s: %s", lock_id, e)
            failures += 1
            continue

        for u in users:
            token = u.get("fcm_id")
            user_id = u.get("user_id")
            notif_id = str(uuid.uuid4())
            try:
                res = send_fcm_with_retry(fcm_key, token, notif_id, lock_id)
                notifications_sent += 1
                logger.info("Sent notif %s to user %s (lock %s)", notif_id, user_id, lock_id)
            except Exception as e:
                logger.exception("FCM send failed for user %s token=%s: %s", user_id, token, e)
                failures += 1

    week_start = start_time.date().isoformat()
    try:
        stats_table.put_item(Item={
            "week_start": week_start,
            "notifications_sent": notifications_sent,
            "clicks": 0,
            "battery_checks_after_notification": 0,
            "created_at": start_time.isoformat()
        })
        logger.info("Wrote stats for week %s: sent=%d, failures=%d", week_start, notifications_sent, failures)
    except Exception as e:
        logger.exception("Failed to write stats: %s", e)

    elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
    return {"status": "ok", "notifications_sent": notifications_sent, "failures": failures, "elapsed_seconds": elapsed}
