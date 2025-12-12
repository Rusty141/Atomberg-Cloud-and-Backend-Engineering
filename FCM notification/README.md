# SAM Package - Lock Battery Notification (DynamoDB-only)

Files:
- template.yaml : AWS SAM template (DynamoDB tables, 2 Lambdas, EventBridge schedule, API Gateway)
- main_lambda_improved.py : weekly job Lambda
- click_lambda_improved.py : click-tracking Lambda
- requirements.txt : dependencies
- deploy.ps1 : PowerShell script to automate deploy steps (see below)
- submission_report.md : 2-page report for submission

Read deploy.ps1 for an automated deploy flow using SAM CLI and AWS CLI.

