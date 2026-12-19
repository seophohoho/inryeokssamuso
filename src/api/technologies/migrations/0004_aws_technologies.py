from django.db import migrations

NAMES = (
    "Amazon EC2 Auto Scaling", "Amazon ECS", "Amazon EKS", "Amazon ECR",
    "AWS Fargate", "AWS Elastic Beanstalk", "Amazon Lightsail", "AWS Batch",
    "Amazon VPC", "Amazon Route 53", "Amazon CloudFront", "Application Load Balancer",
    "Network Load Balancer", "AWS Direct Connect", "AWS Transit Gateway", "AWS PrivateLink",
    "AWS Global Accelerator", "Amazon EBS", "Amazon EFS", "Amazon FSx",
    "AWS Backup", "AWS DataSync", "AWS Storage Gateway", "Amazon Aurora",
    "Amazon ElastiCache", "Amazon DocumentDB", "Amazon Neptune", "AWS DMS",
    "Amazon MemoryDB", "Amazon API Gateway", "AWS AppSync", "Amazon SQS",
    "Amazon SNS", "Amazon SES", "Amazon EventBridge", "AWS Step Functions",
    "AWS IoT Core", "Amazon MQ", "AWS IAM", "AWS IAM Identity Center",
    "Amazon Cognito", "AWS KMS", "AWS Secrets Manager", "AWS Certificate Manager",
    "AWS WAF", "AWS Shield", "Amazon GuardDuty", "Amazon Inspector",
    "Amazon Macie", "AWS CLI", "AWS CDK", "AWS CloudFormation",
    "AWS SAM", "AWS CodeBuild", "AWS CodeDeploy", "AWS CodePipeline",
    "AWS Amplify", "Boto3", "Amazon CloudWatch", "AWS CloudTrail",
    "AWS X-Ray", "AWS Config", "AWS Systems Manager", "AWS Organizations",
    "AWS Cost Explorer", "AWS Budgets", "Amazon Athena", "AWS Glue",
    "Amazon Redshift", "Amazon EMR", "Amazon Kinesis Data Streams", "Amazon Data Firehose",
    "Amazon MSK", "Amazon OpenSearch Service", "Amazon Bedrock", "Amazon SageMaker AI",
    "Amazon Rekognition", "Amazon Textract", "Amazon Transcribe", "Amazon Polly",
)


def fill(apps, schema_editor):
    technology = apps.get_model("technologies", "Technology")
    saved = {name.lower() for name in technology.objects.values_list("name", flat=True)}
    technology.objects.bulk_create([technology(name=name) for name in NAMES if name.lower() not in saved])


class Migration(migrations.Migration):
    dependencies = [("technologies", "0003_expand_technologies")]

    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
