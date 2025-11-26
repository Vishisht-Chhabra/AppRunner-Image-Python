# Hello World App Runner Application

A simple Flask application containerized with Docker for AWS App Runner deployment using image-based deployment from Amazon ECR.

## Local Testing

Build and run the Docker container:

```bash
docker build --platform linux/amd64 -t hello-apprunner .
docker run -p 8000:8000 hello-apprunner
```

Visit http://localhost:8000 to see "Hello World from App Runner!"

## Deploy to AWS App Runner (Image-Based Deployment)

### Prerequisites

1. AWS CLI configured with appropriate credentials
2. Docker installed
3. IAM role for App Runner ECR access (if not exists, create one):

```bash
# Create IAM role for App Runner to access ECR
aws iam create-role \
  --role-name AppRunnerECRAccessRole \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "build.apprunner.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach the AWS managed policy for ECR access
aws iam attach-role-policy \
  --role-name AppRunnerECRAccessRole \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess
```

### Step 1: Create ECR Repository

```bash
aws ecr create-repository --repository-name hello-apprunner --region us-east-1
```

### Step 2: Build and Push Docker Image

**Important:** Build for linux/amd64 platform to ensure compatibility with App Runner:

```bash
# Get your AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=us-east-1

# Build the Docker image for linux/amd64 platform
docker build --platform linux/amd64 -t hello-apprunner .

# Authenticate Docker to ECR
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

# Tag and push the image
docker tag hello-apprunner:latest $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/hello-apprunner:latest
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/hello-apprunner:latest
```

### Step 3: Create App Runner Service

You can create the App Runner service using either the AWS Console or AWS CLI.

#### Option A: Using AWS Console

1. **Navigate to App Runner**
   - Open the AWS Console and go to the App Runner service
   - Click "Create service"

2. **Configure Source**
   - **Source**: Select "Container registry"
   - **Provider**: Choose "Amazon ECR"
   - **Container image URI**: Browse and select your `hello-apprunner:latest` image
   - **Deployment trigger**: Choose "Manual" (or "Automatic" for auto-deploy on new image pushes)
   - **ECR access role**: Select "AppRunnerECRAccessRole" (or create new if needed)
   - Click "Next"

3. **Configure Service**
   - **Service name**: Enter `Hello-AppRunner-Image`
   - **Virtual CPU**: Select "1 vCPU"
   - **Memory**: Select "2 GB"
   - **Port**: Enter `8000` (Critical: Must be 8000)
   - **Environment variables**: Leave empty (or add custom variables if needed)
   - Click "Next"

4. **Configure Health Check** (Optional - defaults work well)
   - **Protocol**: TCP (recommended, default)
   - **Interval**: 10 seconds
   - **Timeout**: 5 seconds
   - **Healthy threshold**: 1
   - **Unhealthy threshold**: 5
   
   Note: You can also use HTTP protocol with path "/" if needed, but TCP is simpler and recommended.

5. **Configure Auto Scaling** (Optional)
   - Keep defaults or adjust based on your needs
   - Click "Next"

6. **Review and Create**
   - Review all settings
   - Click "Create & deploy"
   - Wait 3-5 minutes for deployment to complete

7. **Access Your Application**
   - Once status shows "Running", click on the service
   - Copy the "Default domain" URL
   - Open in browser to see your application

#### Option B: Using AWS CLI

```bash
# Get your AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Create the App Runner service
aws apprunner create-service \
  --service-name Hello-AppRunner-Image \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ACCOUNT_ID'.dkr.ecr.us-east-1.amazonaws.com/hello-apprunner:latest",
      "ImageConfiguration": {
        "Port": "8000"
      },
      "ImageRepositoryType": "ECR"
    },
    "AutoDeploymentsEnabled": false,
    "AuthenticationConfiguration": {
      "AccessRoleArn": "arn:aws:iam::'$ACCOUNT_ID':role/AppRunnerECRAccessRole"
    }
  }' \
  --instance-configuration '{
    "Cpu": "1 vCPU",
    "Memory": "2 GB"
  }' \
  --region us-east-1
```

### Step 4: Monitor Deployment

```bash
# Check service status
aws apprunner list-services --query "ServiceSummaryList[?ServiceName=='Hello-AppRunner-Image'].[ServiceName,Status,ServiceUrl]" --output table

# View application logs
aws logs tail /aws/apprunner/Hello-AppRunner-Image/<service-id>/application --follow
```

The service will be available at the ServiceUrl once deployment completes (typically 3-5 minutes).

## App Runner Configuration Requirements

### Critical Configuration Settings

- **Port: 8000** - This is the standard port that works reliably with App Runner
- **Platform: linux/amd64** - Required for compatibility with App Runner infrastructure
- **WSGI Server: Waitress** - Production-ready pure-Python WSGI server
- **Health Check: TCP (default)** - App Runner uses TCP health checks by default for image-based deployments

## Health Check Configuration

### Key Requirements

- **Port 8000**: Recommended standard port for App Runner applications
- **Platform**: Build images with `--platform linux/amd64` for compatibility
- **Production Server**: Use production-ready WSGI servers (Waitress, Gunicorn, Uvicorn)

### Health Check Types

**TCP Health Check (Default - Recommended)**
- Verifies the port is open and accepting connections
- No additional code required
- Simpler and faster

**HTTP Health Check (Optional)**
- Use when you need custom validation logic
- App Runner uses "Go-http-client" as User-Agent
- Can target specific endpoints (default is `/`)

### Best Practices

- Use TCP health checks for simple applications
- Use HTTP health checks only when you need to verify application state, database connectivity, or dependencies
- Ensure your application starts quickly to pass initial health checks

## Troubleshooting

### Common Issues

1. **Health check failures**: Ensure port 8000 is used and the application starts quickly
2. **Container not starting**: Check application logs in CloudWatch
3. **Platform mismatch**: Always use `--platform linux/amd64` when building
4. **ECR authentication**: Ensure the IAM role has proper ECR access permissions

### Viewing Logs

```bash
# List log groups
aws logs describe-log-groups --log-group-name-prefix /aws/apprunner/Hello-AppRunner-Image

# Tail application logs
aws logs tail /aws/apprunner/Hello-AppRunner-Image/<service-id>/application --follow

# Tail service logs (deployment events)
aws logs tail /aws/apprunner/Hello-AppRunner-Image/<service-id>/service --follow
```

## Clean Up

To delete the App Runner service and ECR repository:

```bash
# Delete App Runner service
aws apprunner delete-service --service-arn <service-arn>

# Delete ECR repository
aws ecr delete-repository --repository-name hello-apprunner --force
```

## References

- [AWS App Runner Official Sample](https://github.com/aws-containers/hello-app-runner)
- [AWS App Runner Documentation](https://docs.aws.amazon.com/apprunner/)
- [App Runner Health Checks](https://docs.aws.amazon.com/apprunner/latest/dg/manage-configure-healthcheck.html)
