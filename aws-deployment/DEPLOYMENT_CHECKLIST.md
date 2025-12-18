# AWS Deployment Checklist

Use this checklist to ensure a smooth deployment process.

## ✅ Pre-Deployment Checklist

### AWS Account Setup
- [ ] AWS account created and verified
- [ ] Billing alerts configured
- [ ] IAM user created with appropriate permissions
- [ ] AWS CLI installed on your local machine
- [ ] AWS CLI configured (`aws configure`)

### Local Environment
- [ ] Git installed
- [ ] Repository cloned locally
- [ ] In the `aws-deployment` directory
- [ ] Scripts have execute permissions (`chmod +x *.sh`)

### Verify AWS CLI Configuration
```bash
# Test AWS CLI
aws sts get-caller-identity

# Should return your account details
```

## 🚀 Deployment Steps

### Step 1: Deploy Infrastructure
- [ ] Run `./deploy-ec2.sh`
- [ ] Note the Instance ID
- [ ] Note the Public IP address
- [ ] Save the `mini-sdl-key.pem` file securely
- [ ] Verify key permissions: `chmod 400 mini-sdl-key.pem`

**Expected Output:**
```
✅ Instance launched: i-1234567890abcdef0
📍 Public IP: 54.123.45.67
```

### Step 2: Wait for Instance Initialization
- [ ] Wait 2-3 minutes for instance to fully boot
- [ ] Test SSH connection:
```bash
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP> "echo 'Connection successful'"
```

### Step 3: Deploy Application
- [ ] Run `./deploy-app-to-instance.sh <PUBLIC_IP>`
- [ ] Wait for Docker installation (2-3 minutes)
- [ ] Wait for container builds (5-10 minutes)
- [ ] Verify deployment completion message

**Expected Output:**
```
🎉 Deployment Complete!
🔗 Your application is now available at:
  • Frontend: http://54.123.45.67:3000
```

### Step 4: Verify Deployment
- [ ] Wait 2-3 minutes for services to start
- [ ] Access Frontend: `http://<PUBLIC_IP>:3000`
- [ ] Access Backend API: `http://<PUBLIC_IP>:8000/docs`
- [ ] Access Airflow: `http://<PUBLIC_IP>:8080` (admin/admin)
- [ ] Create a test experiment
- [ ] Verify experiment completes automatically
- [ ] Check visualization displays data

## 🔍 Post-Deployment Verification

### Check Services Status
```bash
# SSH to instance
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>

# Check containers
cd mini-sdl-platform
docker-compose ps

# All services should show "Up" status
```

### Test Each Service
```bash
# Test backend health
curl http://<PUBLIC_IP>:8000/health

# Test frontend
curl http://<PUBLIC_IP>:3000

# Test Airflow
curl http://<PUBLIC_IP>:8080/health
```

### Create Test Experiment
1. Open frontend: `http://<PUBLIC_IP>:3000`
2. Navigate to "Experiments" tab
3. Click "Create New Experiment"
4. Enter k value (e.g., 5)
5. Submit experiment
6. Verify status changes from "running" to "completed"
7. Check visualization tab shows the result

## 📊 Monitoring Setup

### CloudWatch Alarms (Optional)
- [ ] Enable detailed monitoring
- [ ] Create CPU usage alarm
- [ ] Create disk space alarm
- [ ] Set up billing alerts

### Backup Strategy
- [ ] Create initial AMI snapshot
- [ ] Schedule regular backups
- [ ] Test restore procedure

## 🔒 Security Hardening (Recommended)

### Immediate Actions
- [ ] Change default passwords in docker-compose.yml
- [ ] Restrict SSH access to your IP only
- [ ] Review security group rules
- [ ] Enable AWS CloudTrail logging

### Optional Enhancements
- [ ] Set up Cloudflare for HTTPS
- [ ] Configure custom domain
- [ ] Enable AWS WAF (if needed)
- [ ] Set up VPC flow logs

## 📝 Documentation

### Save Important Information
- [ ] Instance ID: ________________
- [ ] Public IP: ________________
- [ ] Security Group ID: ________________
- [ ] Key Pair Name: mini-sdl-key
- [ ] Region: ________________
- [ ] Deployment Date: ________________

### Access Credentials
- [ ] Airflow: admin / admin
- [ ] Database: sdl_user / sdl_password
- [ ] SSH Key: mini-sdl-key.pem (saved securely)

## 🎯 Success Criteria

Your deployment is successful when:
- ✅ All containers are running (`docker-compose ps` shows "Up")
- ✅ Frontend loads at `http://<PUBLIC_IP>:3000`
- ✅ Backend API responds at `http://<PUBLIC_IP>:8000/health`
- ✅ Can create and complete experiments
- ✅ Visualization displays experiment results
- ✅ Airflow dashboard accessible
- ✅ WebSocket connections work (real-time updates)

## ⚠️ Common Issues & Solutions

### Issue: Cannot SSH to instance
**Solution:**
```bash
# Check key permissions
chmod 400 mini-sdl-key.pem

# Verify security group allows SSH from your IP
aws ec2 describe-security-groups --group-ids <SG_ID>
```

### Issue: Services not starting
**Solution:**
```bash
# SSH to instance and check logs
ssh -i mini-sdl-key.pem ec2-user@<PUBLIC_IP>
cd mini-sdl-platform
docker-compose logs

# Restart services
docker-compose restart
```

### Issue: Out of memory
**Solution:**
```bash
# Check memory usage
free -h

# If needed, upgrade to t2.small
# Stop instance, change type, restart
```

### Issue: Cannot access application
**Solution:**
1. Verify security group allows ports 3000, 8000, 8080
2. Check instance is running
3. Wait 2-3 minutes after deployment
4. Check container logs for errors

## 🧹 Cleanup Checklist (When Done)

To remove all resources and stop charges:
- [ ] Terminate EC2 instance
- [ ] Delete security group
- [ ] Delete key pair
- [ ] Remove AMI snapshots
- [ ] Delete CloudWatch alarms
- [ ] Remove Route 53 records (if created)

```bash
# Terminate instance
aws ec2 terminate-instances --instance-ids <INSTANCE_ID>

# Wait for termination
aws ec2 wait instance-terminated --instance-ids <INSTANCE_ID>

# Delete security group
aws ec2 delete-security-group --group-id <SG_ID>

# Delete key pair
aws ec2 delete-key-pair --key-name mini-sdl-key
rm mini-sdl-key.pem
```

---

## 📞 Need Help?

If you encounter issues not covered here:
1. Check the main README.md for detailed troubleshooting
2. Review AWS CloudWatch logs
3. Check application logs via SSH
4. Verify all prerequisites are met

**Remember:** Most issues are resolved by waiting 2-3 minutes for services to fully start!