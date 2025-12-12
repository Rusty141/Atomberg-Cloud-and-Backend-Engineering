# PowerShell deploy script for SAM project
# Usage: Open PowerShell, navigate to this folder, run: .\deploy.ps1

param(
    [string]$StackName = "lock-notif-stack",
    [string]$Region = "ap-south-1",
    [string]$SSMParam = "/atomberg/fcm_server_key"
)

Write-Host "Checking prerequisites..."
sam --version > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Error "SAM CLI not found. Install SAM CLI first: https://aws.amazon.com/serverless/sam/"
    exit 1
}

aws --version > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Error "AWS CLI not found. Install and configure AWS CLI first."
    exit 1
}

# 1. Prompt for FCM key and store in SSM
$fcm = Read-Host "Enter FCM Server Key (will be stored in SSM SecureString)"
if ([string]::IsNullOrWhiteSpace($fcm)) {
    Write-Error "FCM key is required."
    exit 1
}

Write-Host "Storing FCM key in SSM Parameter Store..."
aws ssm put-parameter --name $SSMParam --value $fcm --type "SecureString" --overwrite --region $Region
if ($LASTEXITCODE -ne 0) { Write-Error "Failed to store SSM parameter"; exit 1 }

# 2. Build SAM
Write-Host "Building SAM application..."
sam build
if ($LASTEXITCODE -ne 0) { Write-Error "sam build failed"; exit 1 }

# 3. Deploy SAM (guided for first time)
Write-Host "Deploying with sam deploy --guided. Follow prompts (accept defaults recommended)."
sam deploy --guided --stack-name $StackName --region $Region
if ($LASTEXITCODE -ne 0) { Write-Error "sam deploy failed"; exit 1 }

Write-Host "Deployment complete. Run 'sam deploy' again for non-interactive deploys."
Write-Host "After deployment, get the API Url from CloudFormation outputs or SAM output and set API_HOST env var on the 'lock-notif-main' Lambda (use console or aws lambda update-function-configuration)."
