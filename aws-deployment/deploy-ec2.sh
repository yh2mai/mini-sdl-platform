#!/bin/bash

# Mini SDL Platform - AWS EC2 Deployment Script
# Cost-effective deployment without load balancer

set -e

echo "🚀 Mini SDL Platform - AWS EC2 Deployment"
echo "=========================================="

# Configuration
INSTANCE_TYPE="t2.micro"
KEY_NAME="mini-sdl-key"
SECURITY_GROUP_NAME="mini-sdl-sg"
INSTANCE_NAME="mini-sdl-platform"

# Check if AWS CLI is configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS CLI not configured. Please run 'aws configure' first."
    exit 1
fi

echo "✅ AWS CLI configured"

# Get default VPC
VPC_ID=$(aws ec2 describe-vpcs --filters "Name=is-default,Values=true" --query 'Vpcs[0].VpcId' --output text)
if [ "$VPC_ID" = "None" ]; then
    echo "❌ No default VPC found. Please create a VPC first."
    exit 1
fi
echo "✅ Using VPC: $VPC_ID"

# Create security group
echo "📋 Creating security group..."
SECURITY_GROUP_ID=$(aws ec2 create-security-group \
    --group-name $SECURITY_GROUP_NAME \
    --description "Security group for Mini SDL Platform" \
    --vpc-id $VPC_ID \
    --query 'GroupId' \
    --output text 2>/dev/null || \
    aws ec2 describe-security-groups \
    --group-names $SECURITY_GROUP_NAME \
    --query 'SecurityGroups[0].GroupId' \
    --output text)

echo "✅ Security Group ID: $SECURITY_GROUP_ID"

# Configure security group rules
echo "🔒 Configuring security group rules..."

# SSH access (port 22)
aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 22 \
    --cidr 0.0.0.0/0 \
    --no-cli-pager 2>/dev/null || echo "SSH rule already exists"

# Frontend access (port 3000)
aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 3000 \
    --cidr 0.0.0.0/0 \
    --no-cli-pager 2>/dev/null || echo "Frontend rule already exists"

# Backend API access (port 8000)
aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 8000 \
    --cidr 0.0.0.0/0 \
    --no-cli-pager 2>/dev/null || echo "Backend rule already exists"

# Airflow access (port 8080)
aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 8080 \
    --cidr 0.0.0.0/0 \
    --no-cli-pager 2>/dev/null || echo "Airflow rule already exists"

echo "✅ Security group configured"

# Check if key pair exists
if ! aws ec2 describe-key-pairs --key-names $KEY_NAME &> /dev/null; then
    echo "🔑 Creating EC2 key pair..."
    aws ec2 create-key-pair \
        --key-name $KEY_NAME \
        --query 'KeyMaterial' \
        --output text > ${KEY_NAME}.pem
    chmod 400 ${KEY_NAME}.pem
    echo "✅ Key pair created: ${KEY_NAME}.pem"
    echo "⚠️  IMPORTANT: Save the ${KEY_NAME}.pem file securely!"
else
    echo "✅ Key pair already exists: $KEY_NAME"
fi

# Get latest Amazon Linux 2 AMI
echo "🔍 Finding latest Amazon Linux 2 AMI..."
AMI_ID=$(aws ec2 describe-images \
    --owners amazon \
    --filters "Name=name,Values=amzn2-ami-hvm-*-x86_64-gp2" \
    --query 'Images | sort_by(@, &CreationDate) | [-1].ImageId' \
    --output text)

echo "✅ Using AMI: $AMI_ID"

# Launch EC2 instance
echo "🚀 Launching EC2 instance..."
INSTANCE_ID=$(aws ec2 run-instances \
    --image-id $AMI_ID \
    --instance-type $INSTANCE_TYPE \
    --key-name $KEY_NAME \
    --security-group-ids $SECURITY_GROUP_ID \
    --associate-public-ip-address \
    --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" \
    --query 'Instances[0].InstanceId' \
    --output text)

echo "✅ Instance launched: $INSTANCE_ID"

# Wait for instance to be running
echo "⏳ Waiting for instance to be running..."
aws ec2 wait instance-running --instance-ids $INSTANCE_ID

# Get public IP
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids $INSTANCE_ID \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text)

echo "✅ Instance is running!"
echo "📍 Public IP: $PUBLIC_IP"

# Create deployment script for the instance
cat > deploy-app.sh << 'EOF'
#!/bin/bash
set -e

echo "🐳 Installing Docker and Docker Compose..."

# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker git
sudo service docker start
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installations
docker --version
docker-compose --version

echo "✅ Docker and Docker Compose installed successfully!"

# Note: Application deployment will be done separately
echo "🎯 Ready for application deployment!"
EOF

echo ""
echo "🎉 AWS Infrastructure Setup Complete!"
echo "======================================"
echo ""
echo "📋 Deployment Summary:"
echo "  • Instance ID: $INSTANCE_ID"
echo "  • Public IP: $PUBLIC_IP"
echo "  • Security Group: $SECURITY_GROUP_ID"
echo "  • Key Pair: $KEY_NAME"
echo ""
echo "🔗 Access URLs (after app deployment):"
echo "  • Frontend: http://$PUBLIC_IP:3000"
echo "  • Backend API: http://$PUBLIC_IP:8000"
echo "  • API Docs: http://$PUBLIC_IP:8000/docs"
echo "  • Airflow: http://$PUBLIC_IP:8080"
echo ""
echo "📝 Next Steps:"
echo "  1. Wait 2-3 minutes for instance to fully initialize"
echo "  2. Run: ./deploy-app-to-instance.sh $PUBLIC_IP"
echo "  3. Access your application!"
echo ""
echo "🔑 SSH Access:"
echo "  ssh -i ${KEY_NAME}.pem ec2-user@$PUBLIC_IP"