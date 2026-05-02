#!/bin/bash
# Cloud Security Setup Script - Automates IAM, Encryption, and Storage Security

echo "=========================================="
echo "🔐 CLOUD SECURITY SETUP SCRIPT"
echo "=========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if AWS CLI is configured
check_aws_cli() {
    echo -e "\n${YELLOW}Checking AWS CLI configuration...${NC}"
    if ! command -v aws &> /dev/null; then
        echo -e "${RED}❌ AWS CLI not found. Please install AWS CLI first.${NC}"
        exit 1
    fi
    
    if ! aws sts get-caller-identity &> /dev/null; then
        echo -e "${RED}❌ AWS CLI not configured. Run 'aws configure' first.${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✅ AWS CLI is configured${NC}"
}

# Function to create IAM policies
create_iam_policies() {
    echo -e "\n${YELLOW}Creating IAM policies...${NC}"
    
    # Create admin policy
    aws iam create-policy \
        --policy-name MultiCloudAdminPolicy \
        --policy-document file://iam_policies/admin_policy.json \
        --description "Admin policy with MFA requirement" \
        --query 'Policy.Arn' --output text
    
    # Create read-only policy
    aws iam create-policy \
        --policy-name MultiCloudReadOnlyPolicy \
        --policy-document file://iam_policies/readonly_policy.json \
        --description "Read-only access with restrictions" \
        --query 'Policy.Arn' --output text
    
    # Create S3 access policy
    aws iam create-policy \
        --policy-name SecureS3AccessPolicy \
        --policy-document file://iam_policies/s3_access_policy.json \
        --description "Secure S3 access with encryption enforcement" \
        --query 'Policy.Arn' --output text
    
    echo -e "${GREEN}✅ IAM policies created${NC}"
}

# Function to create KMS keys
create_kms_keys() {
    echo -e "\n${YELLOW}Creating KMS keys...${NC}"
    
    # Create master encryption key
    MASTER_KEY_ID=$(aws kms create-key \
        --description "Master encryption key for secure storage" \
        --key-usage ENCRYPT_DECRYPT \
        --customer-master-key-spec SYMMETRIC_DEFAULT \
        --query 'KeyMetadata.KeyId' --output text)
    
    # Apply key policy
    aws kms put-key-policy \
        --key-id $MASTER_KEY_ID \
        --policy-name default \
        --policy file://encryption/kms_key_policy.json
    
    # Create alias
    aws kms create-alias \
        --alias-name alias/secure-master-key \
        --target-key-id $MASTER_KEY_ID
    
    echo -e "${GREEN}✅ KMS key created: $MASTER_KEY_ID${NC}"
    
    # Create S3 bucket key
    S3_KEY_ID=$(aws kms create-key \
        --description "S3 bucket encryption key" \
        --key-usage ENCRYPT_DECRYPT \
        --query 'KeyMetadata.KeyId' --output text)
    
    aws kms create-alias \
        --alias-name alias/s3-encryption-key \
        --target-key-id $S3_KEY_ID
    
    echo -e "${GREEN}✅ S3 encryption key created: $S3_KEY_ID${NC}"
}

# Function to create secure S3 bucket
create_secure_bucket() {
    echo -e "\n${YELLOW}Creating secure S3 bucket...${NC}"
    
    BUCKET_NAME="secure-company-data-$(date +%s)"
    
    # Create bucket
    aws s3api create-bucket \
        --bucket $BUCKET_NAME \
        --region us-east-1 \
        --object-ownership BucketOwnerEnforced
    
    # Enable versioning
    aws s3api put-bucket-versioning \
        --bucket $BUCKET_NAME \
        --versioning-configuration Status=Enabled
    
    # Apply bucket policy
    aws s3api put-bucket-policy \
        --bucket $BUCKET_NAME \
        --policy file://secure_storage/s3_bucket_policy.json
    
    # Enable default encryption
    aws s3api put-bucket-encryption \
        --bucket $BUCKET_NAME \
        --server-side-encryption-configuration file://secure_storage/bucket_encryption.json
    
    # Apply lifecycle rules
    aws s3api put-bucket-lifecycle-configuration \
        --bucket $BUCKET_NAME \
        --lifecycle-configuration file://secure_storage/lifecycle_rules.json
    
    # Block public access
    aws s3api put-public-access-block \
        --bucket $BUCKET_NAME \
        --public-access-block-configuration \
        BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
    
    echo -e "${GREEN}✅ Secure bucket created: $BUCKET_NAME${NC}"
    echo "$BUCKET_NAME" > .bucket_name
}

# Function to enable CloudTrail for auditing
enable_cloudtrail() {
    echo -e "\n${YELLOW}Enabling CloudTrail for audit logging...${NC}"
    
    TRAIL_NAME="MultiCloudSecurityTrail"
    LOG_BUCKET="cloudtrail-logs-$(date +%s)"
    
    # Create log bucket
    aws s3api create-bucket --bucket $LOG_BUCKET --region us-east-1
    
    # Enable versioning on log bucket
    aws s3api put-bucket-versioning \
        --bucket $LOG_BUCKET \
        --versioning-configuration Status=Enabled
    
    # Apply bucket policy for CloudTrail
    cat > /tmp/trail-policy.json << EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "cloudtrail.amazonaws.com"
            },
            "Action": "s3:PutObject",
            "Resource": "arn:aws:s3:::$LOG_BUCKET/AWSLogs/*",
            "Condition": {
                "StringEquals": {
                    "s3:x-amz-acl": "bucket-owner-full-control"
                }
            }
        }
    ]
}
EOF
    
    aws s3api put-bucket-policy \
        --bucket $LOG_BUCKET \
        --policy file:///tmp/trail-policy.json
    
    # Create trail
    aws cloudtrail create-trail \
        --name $TRAIL_NAME \
        --s3-bucket-name $LOG_BUCKET \
        --enable-log-file-validation \
        --is-multi-region-trail
    
    # Start logging
    aws cloudtrail start-logging --name $TRAIL_NAME
    
    echo -e "${GREEN}✅ CloudTrail enabled: $TRAIL_NAME${NC}"
    echo -e "${GREEN}✅ Log bucket: $LOG_BUCKET${NC}"
}

# Main execution
main() {
    check_aws_cli
    
    echo -e "\n${YELLOW}Starting cloud security setup...${NC}"
    echo "This will create IAM policies, KMS keys, secure S3 buckets, and CloudTrail"
    read -p "Continue? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
    
    create_iam_policies
    create_kms_keys
    create_secure_bucket
    enable_cloudtrail
    
    echo -e "\n${GREEN}=========================================="
    echo "✅ CLOUD SECURITY SETUP COMPLETE!"
    echo "==========================================${NC}"
    echo -e "\n📋 Next steps:"
    echo "1. Review IAM policies in AWS Console"
    echo "2. Test encryption by uploading files to S3 bucket"
    echo "3. Monitor CloudTrail for access logs"
    echo "4. Run 'python scripts/audit_logs.py' to generate security reports"
}

# Run main function
main