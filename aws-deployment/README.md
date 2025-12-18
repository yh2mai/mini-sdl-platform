# Mini SDL Platform - AWS Deployment Guide

This guide will help you deploy the Mini SDL Platform to AWS using a cost-effective EC2 approach without a load balancer.

## 📋 Prerequisites

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
3. **Git** for cloning the repository
4. **Basic terminal/command line** knowledge

## 💰 Cost Estimate

- **EC2 t2.micro**: Free (AWS Free Tier)
- **RDS db.t3.micro**: Free (AWS Free Tier) - Optional
- **Data Transfer**: Minimal cost
- **Total Monthly Cost**: ~$0-1 (Free Tier eligible)

## 🚀 Quick Deployment

### Step 1: Setup AWS CLI

```bash
# Install AWS CLI (if not already installed)
# macOS
brew install awscli

# Windows
# Download from: https://aws.amazon.com/cli/

# Linux
sudo apt-get install awscli

# Configure AWS CLI
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key  
# Enter your default region (e.g., us-east-1)
# Enter output format: json
```

### Step 2: Clone and Navigate

```bash
# Clone your repository
git clone <your-repo-url>
cd mini-sdl-platform/aws-deployment

# Make scripts executable
chmod +x *.sh
```

### Step 3: Deploy Infrastructure

```bash
# Deploy AWS infrastructure (EC2, Security Groups, etc.)
./deploy-ec2.sh
```

This script will:
- ✅ Create security groups with proper ports
- ✅ Generate SSH key pair
- ✅ Launch EC2 t2.micro instance
- ✅ Configure networking
- ✅ Provide connection details

### Step 4: Deploy Application

```bash
# Deploy application to the EC2 instance
# Replace <PUBLIC_IP> with the IP from step 3
./deploy-app-to-instance.sh <PUBLIC_IP>

# Example:
./deploy-app-to-instance.sh 54.123.45.67
```

This script will:
- ✅ Install Docker and Docker Compose
- ✅ Upload application code
- ✅ Build and start all containers
- ✅ Configure services for AWS environment

### Step 5: Access Your Application

After deployment (wait 2-3 minutes for services to start):

- **Frontend**: `http://<PUBLIC_IP>:3000`
- **Backend API**: `http://<PUBLIC_IP>:8000`
- **API Docs**: `http://<PUBLIC_IP>:8000/docs`
- **Airflow**: `http://<PUBLIC_IP>:8080` (admin/admin)

## 🔧 Management Commands

### SSH to Instance
```bash
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
```

### View Application Logs
```bash
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
cd mini-sdl-platform
docker-compose logs -f
```

### Restart Services
```bash
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
cd mini-sdl-platform
docker-compose restart
```

### Update Application
```bash
# SSH to instance
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>

# Pull latest changes
cd mini-sdl-platform
git pull origin main

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

### Stop Application
```bash
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
cd mini-sdl-platform
docker-compose down
```

## 🔒 Security Configuration

The deployment creates security groups with these ports open:

| Port | Service | Access |
|------|---------|--------|
| 22 | SSH | Your IP only |
| 3000 | Frontend | Public |
| 8000 | Backend API | Public |
| 8080 | Airflow | Public |

### Secure SSH Access (Recommended)

```bash
# Restrict SSH to your IP only
YOUR_IP=$(curl -s ifconfig.me)
aws ec2 authorize-security-group-ingress \
    --group-id <SECURITY_GROUP_ID> \
    --protocol tcp \
    --port 22 \
    --cidr $YOUR_IP/32
```

## 🌐 Custom Domain Setup (Optional)

### Option 1: Route 53 + Domain ($1/month)

```bash
# 1. Register domain in Route 53
aws route53 create-hosted-zone --name yourdomain.com --caller-reference $(date +%s)

# 2. Create A record pointing to EC2 IP
aws route53 change-resource-record-sets \
    --hosted-zone-id <ZONE_ID> \
    --change-batch file://dns-record.json
```

### Option 2: Cloudflare (Free HTTPS)

1. Point your domain to Cloudflare
2. Add A record: `yourdomain.com` → `<EC2_PUBLIC_IP>`
3. Enable SSL/TLS in Cloudflare dashboard
4. Access via: `https://yourdomain.com:3000`

## 📊 Monitoring & Maintenance

### CloudWatch Monitoring
```bash
# Enable detailed monitoring
aws ec2 monitor-instances --instance-ids <INSTANCE_ID>

# Create CPU alarm
aws cloudwatch put-metric-alarm \
    --alarm-name "High-CPU-Usage" \
    --alarm-description "Alarm when CPU exceeds 80%" \
    --metric-name CPUUtilization \
    --namespace AWS/EC2 \
    --statistic Average \
    --period 300 \
    --threshold 80 \
    --comparison-operator GreaterThanThreshold \
    --dimensions Name=InstanceId,Value=<INSTANCE_ID> \
    --evaluation-periods 2
```

### Backup Strategy
```bash
# Create AMI backup
aws ec2 create-image \
    --instance-id <INSTANCE_ID> \
    --name "mini-sdl-backup-$(date +%Y%m%d)" \
    --description "Mini SDL Platform backup"
```

## 🔧 Troubleshooting

### Services Not Starting
```bash
# Check container status
docker-compose ps

# View logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres

# Restart specific service
docker-compose restart backend
```

### Cannot Access Application
1. **Check Security Groups**: Ensure ports 3000, 8000, 8080 are open
2. **Check Instance Status**: Ensure EC2 instance is running
3. **Check Services**: SSH to instance and verify containers are running
4. **Check Logs**: Look for errors in application logs

### SSH Connection Issues
```bash
# Check key permissions
chmod 400 mini-sdl-key.pem

# Test connection
ssh -i mini-sdl-key.pem -v ec2-user@<PUBLIC_IP>
```

### Out of Memory Issues
```bash
# Check memory usage
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
free -h
docker stats

# If needed, upgrade to t2.small ($8.5/month)
aws ec2 modify-instance-attribute \
    --instance-id <INSTANCE_ID> \
    --instance-type Value=t2.small
```

## 💡 Cost Optimization Tips

1. **Use Free Tier**: Stay within t2.micro limits
2. **Stop When Not Needed**: Stop instance during non-use periods
3. **Monitor Usage**: Set up billing alerts
4. **Clean Up**: Remove unused AMIs and snapshots

## 🔄 Scaling Options

When you outgrow the single EC2 setup:

1. **Add Load Balancer**: For high availability
2. **Use RDS**: For managed database
3. **ECS Fargate**: For container orchestration
4. **Auto Scaling**: For traffic spikes

## 📞 Support

If you encounter issues:

1. Check the troubleshooting section above
2. Review AWS CloudWatch logs
3. Check application logs via SSH
4. Verify security group configurations

## 🧹 Cleanup

To remove all AWS resources:

```bash
# Terminate EC2 instance
aws ec2 terminate-instances --instance-ids <INSTANCE_ID>

# Delete security group (after instance is terminated)
aws ec2 delete-security-group --group-id <SECURITY_GROUP_ID>

# Delete key pair
aws ec2 delete-key-pair --key-name mini-sdl-key
rm mini-sdl-key.pem
```

---

**🎉 Congratulations!** Your Mini SDL Platform is now running on AWS with minimal cost and maximum efficiency!