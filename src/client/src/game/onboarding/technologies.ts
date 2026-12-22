import type { Technology } from "@shared/types/contracts";
import { matches } from "../ui/match";

export const CLOUD = "클라우드·인프라";
const cloudHighlights = ["AWS", "GCP", "Azure", "Docker", "Docker Compose", "Kubernetes", "Terraform", "Nginx", "Linux", "Amazon EC2", "Amazon S3", "Amazon RDS", "AWS Lambda"];

export const findTechnologies = (technologies: Technology[], word: string) =>
  technologies.filter(({ name, aliases }) => matches(word, [name, ...aliases]));

export function visibleCloudItems(items: Technology[], picked: string[], expanded: boolean) {
  const primary = items.filter(({ name }) => cloudHighlights.includes(name));
  const extra = items.filter(({ name }) => !cloudHighlights.includes(name));

  return {
    visible: primary.concat(expanded ? extra : extra.filter(({ id }) => picked.includes(id))),
    primaryCount: primary.length,
  };
}

const categories: Record<string, string[]> = {
  "프로그래밍 언어": ["Python", "Java", "Kotlin", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Rust", "Swift", "Dart", "PHP", "Ruby", "Scala", "R", "Lua", "SQL", "Shell", "Bash", "PowerShell", "Elixir", "Haskell", "Zig"],
  "프론트엔드": ["HTML", "CSS", "React", "Next.js", "Vue", "Nuxt", "Angular", "Svelte", "Redux", "Vite", "Tailwind CSS", "D3.js", "Pinia", "Zustand", "TanStack Query", "Sass", "Storybook", "SvelteKit"],
  "백엔드·API": ["Spring Boot", "Spring Security", "JPA", "QueryDSL", "Django", "Django REST Framework", "FastAPI", "Flask", "Node.js", "Express", "NestJS", "Colyseus", "GraphQL", "gRPC", "Celery", "Spring MVC", "Spring WebFlux", "MyBatis", "Hibernate", "ASP.NET Core", "Laravel", "Ruby on Rails", "Gin", "Prisma", "OpenAPI"],
  "데이터베이스·검색": ["MySQL", "PostgreSQL", "MariaDB", "Oracle", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Cassandra", "InfluxDB", "Firebase", "Supabase", "Neo4j", "pgvector", "SQL Server", "OpenSearch", "ClickHouse", "DuckDB", "Qdrant", "Milvus"],
  "보안·인증": ["OAuth 2.0", "OpenID Connect", "JWT", "SAML", "WebAuthn", "Keycloak", "IAM", "TLS", "OpenSSL", "HashiCorp Vault", "OWASP Top 10", "WAF"],
  "보안 분석·관제": ["Wireshark", "Burp Suite", "OWASP ZAP", "Splunk", "Wazuh", "Suricata", "Snort", "YARA", "Ghidra", "Volatility", "Trivy", "Semgrep"],
  "테스트·QA": ["JUnit", "Mockito", "pytest", "Jest", "Vitest", "Testing Library", "Playwright", "Cypress", "Selenium", "Appium", "Postman"],
  "모바일": ["Android", "iOS", "Jetpack Compose", "SwiftUI", "Flutter", "React Native", "Expo", "Kotlin Multiplatform", "UIKit", "Room", "Retrofit"],
  "게임·그래픽": ["Three.js", "WebGL", "Phaser", "Unity", "Unreal Engine", "Blender", "Godot", "OpenGL", "Vulkan", "WebGPU", "DirectX", "GLSL"],
  "실시간 통신": ["WebRTC", "WebSocket", "Socket.IO", "SSE", "STOMP"],
  "데이터 엔지니어링·분석": ["Kafka", "RabbitMQ", "Spark", "Hadoop", "Flink", "Airflow", "dbt", "Hive", "BigQuery", "Snowflake", "Tableau", "Pandas", "NumPy", "Databricks", "Apache Beam", "Debezium", "Polars", "Jupyter", "Power BI", "Matplotlib", "Seaborn"],
  "AI·머신러닝": ["scikit-learn", "PyTorch", "TensorFlow", "Keras", "Hugging Face", "LangChain", "LangGraph", "RAG", "LLM", "MLflow", "ONNX", "TensorRT", "YOLO", "OpenCV", "MediaPipe", "XGBoost", "LightGBM", "Transformers", "LlamaIndex", "vLLM", "Ollama", "FAISS", "NLP"],
  [CLOUD]: [
    ...cloudHighlights,
    "Helm", "Ansible", "Cloudflare", "Istio",
    "Amazon EC2 Auto Scaling", "Amazon ECS", "Amazon EKS", "Amazon ECR", "AWS Fargate", "AWS Elastic Beanstalk", "Amazon Lightsail", "AWS Batch",
    "Amazon VPC", "Amazon Route 53", "Amazon CloudFront", "Application Load Balancer", "Network Load Balancer", "AWS Direct Connect", "AWS Transit Gateway", "AWS PrivateLink", "AWS Global Accelerator",
    "Amazon EBS", "Amazon EFS", "Amazon FSx", "AWS Backup", "AWS DataSync", "AWS Storage Gateway",
    "DynamoDB", "Amazon Aurora", "Amazon ElastiCache", "Amazon DocumentDB", "Amazon Neptune", "AWS DMS", "Amazon MemoryDB",
    "Amazon API Gateway", "AWS AppSync", "Amazon SQS", "Amazon SNS", "Amazon SES", "Amazon EventBridge", "AWS Step Functions", "AWS IoT Core", "Amazon MQ",
    "AWS IAM", "AWS IAM Identity Center", "Amazon Cognito", "AWS KMS", "AWS Secrets Manager", "AWS Certificate Manager", "AWS WAF", "AWS Shield", "Amazon GuardDuty", "Amazon Inspector", "Amazon Macie",
    "AWS CLI", "AWS CDK", "AWS CloudFormation", "AWS SAM", "AWS CodeBuild", "AWS CodeDeploy", "AWS CodePipeline", "AWS Amplify", "Boto3",
    "Amazon CloudWatch", "AWS CloudTrail", "AWS X-Ray", "AWS Config", "AWS Systems Manager", "AWS Organizations", "AWS Cost Explorer", "AWS Budgets",
    "Amazon Athena", "AWS Glue", "Amazon Redshift", "Amazon EMR", "Amazon Kinesis Data Streams", "Amazon Data Firehose", "Amazon MSK", "Amazon OpenSearch Service", "Amazon Bedrock", "Amazon SageMaker AI", "Amazon Rekognition", "Amazon Textract", "Amazon Transcribe", "Amazon Polly",
  ],
  "버전 관리·CI/CD": ["Git", "GitHub Actions", "GitLab CI", "Jenkins", "Argo CD", "GitHub", "GitLab", "Bitbucket", "CircleCI"],
  "모니터링·성능 테스트": ["Prometheus", "Grafana", "ELK Stack", "JMeter", "k6", "OpenTelemetry", "Jaeger", "Loki", "Sentry", "Datadog", "Locust"],
  "임베디드·하드웨어": ["Embedded C", "Assembly", "Embedded Linux", "Linux Device Driver", "Yocto", "RTOS", "FreeRTOS", "Zephyr", "Arduino", "Raspberry Pi", "STM32", "ESP32", "NVIDIA Jetson", "ARM Cortex-M", "FPGA", "Verilog", "SystemVerilog", "VHDL", "PlatformIO", "STM32CubeIDE", "ESP-IDF", "Vivado"],
  "통신·IoT": ["UART", "SPI", "I2C", "CAN", "Modbus", "MQTT", "Bluetooth LE", "Zigbee", "LoRa", "TCP/IP", "UDP", "CoAP", "LoRaWAN", "NFC"],
  "산업 제어·로보틱스": ["PLC", "AUTOSAR", "Qt", "MATLAB", "Simulink", "ROS", "ROS 2", "Gazebo", "SLAM", "LiDAR", "Nav2", "MoveIt 2", "RViz", "Isaac Sim"],
  "블록체인": ["Solidity", "Ethereum", "Web3.js", "ethers.js", "Hardhat", "Foundry", "Hyperledger Fabric"],
  "디자인·영상": ["Figma", "Adobe Photoshop", "Adobe Illustrator", "Adobe XD", "Premiere Pro", "After Effects", "DaVinci Resolve"],
  "기획·협업": ["Jira", "Confluence", "Notion", "Miro"],
};

const categoryByName = new Map(
  Object.entries(categories).flatMap(([title, names]) => names.map((name) => [name.toLowerCase(), title] as const)),
);

export function groupTechnologies(technologies: Technology[]) {
  const groups = new Map<string, Technology[]>();
  for (const title of [...Object.keys(categories), "기타"]) groups.set(title, []);
  for (const technology of technologies) {
    const title = categoryByName.get(technology.name.toLowerCase()) ?? "기타";
    groups.get(title)?.push(technology);
  }
  return [...groups].filter(([, items]) => items.length);
}
