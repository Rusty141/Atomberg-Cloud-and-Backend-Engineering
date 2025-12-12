Lock Battery Reminder — Serverless Notification System
Candidate: Rahul Desai
Role applied: Cloud & Backend Engineering Intern

Summary
-------
This project provides a fully serverless, DynamoDB-only pipeline that notifies users whose locks have not had a battery check in over 30 days. It is production-ready, free at small scale using AWS free-tier and Firebase Cloud Messaging (FCM). The system uses AWS Lambda (Python), DynamoDB, API Gateway, EventBridge, and SSM Parameter Store for secrets. It supports tracking notification clicks and weekly campaign metrics.

Architecture
------------
- DynamoDB tables:
  - locks: lock_id, battery_last_checked_timestamp (epoch ms)
  - lock_user_mapping: lock_id (PK), user_id (SK), fcm_id
  - notification_clicks: notification_id, clicked_at
  - notification_campaign_stats: week_start, notifications_sent, clicks, battery_checks_after_notification
- AWS Lambda:
  - lock-notif-main: weekly job scanning locks and sending FCM notifications
  - lock-notif-click: API endpoint to record clicks and redirect users
- FCM: Firebase Cloud Messaging for push delivery
- SSM Parameter Store: securely stores FCM server key

Key Improvements
----------------
- Paginated DynamoDB scans for large tables
- Resilient FCM sends with retries and exponential backoff
- Secure storage of FCM key in SSM (SecureString)
- Robust logging for CloudWatch troubleshooting
- Weekly stats persisted for campaign measurement

Deployment & Test Steps (high level)
-----------------------------------
1. Store FCM key:
   aws ssm put-parameter --name "/atomberg/fcm_server_key" --value "<FCM_KEY>" --type "SecureString" --overwrite --region ap-south-1
2. Build & deploy with SAM:
   sam build
   sam deploy --guided
3. After deploy, retrieve API URL from SAM outputs and set API_HOST env var in MainLambda to the API host.
4. Seed DynamoDB:
   - Add lock with old timestamp (40+ days)
   - Add a lock_user_mapping entry with a device FCM token
5. Invoke main Lambda (manually) and confirm device receives notification.
6. Click notification to trigger API and check notification_clicks table.

Cost & Security
---------------
- Uses DynamoDB + Lambda + API Gateway + SSM + FCM; fits AWS free-tier at low volume.
- No RDS or NAT gateway required.
- Use least-privilege IAM and SSM SecureString; rotate keys regularly.

Next steps / Extensions
-----------------------
- Add CTR computation and weekly dashboard (Metabase/Grafana)
- Add deduplication and rate-limiting per user
- Add CI/CD for SAM deployment

Contact
-------
Rahul Desai
