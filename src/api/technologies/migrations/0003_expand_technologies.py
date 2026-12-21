from django.db import migrations

NAMES = (
    "OAuth 2.0", "OpenID Connect", "JWT", "SAML", "WebAuthn", "Keycloak", "IAM", "TLS", "OpenSSL", "HashiCorp Vault", "OWASP Top 10", "WAF",
    "Wireshark", "Burp Suite", "OWASP ZAP", "Splunk", "Wazuh", "Suricata", "Snort", "YARA", "Ghidra", "Volatility", "Trivy", "Semgrep",
    "JUnit", "Mockito", "pytest", "Jest", "Vitest", "Testing Library", "Playwright", "Cypress", "Selenium", "Appium", "Postman",
    "Bash", "PowerShell", "Elixir", "Haskell", "Zig",
    "Pinia", "Zustand", "TanStack Query", "Sass", "Storybook", "SvelteKit",
    "Spring MVC", "Spring WebFlux", "MyBatis", "Hibernate", "ASP.NET Core", "Laravel", "Ruby on Rails", "Gin", "Prisma", "OpenAPI",
    "Socket.IO", "SSE", "STOMP",
    "Expo", "Kotlin Multiplatform", "UIKit", "Room", "Retrofit",
    "Godot", "OpenGL", "Vulkan", "WebGPU", "DirectX", "GLSL",
    "SQL Server", "OpenSearch", "ClickHouse", "DuckDB", "Qdrant", "Milvus",
    "Databricks", "Apache Beam", "Debezium", "Polars", "Jupyter", "Power BI", "Matplotlib", "Seaborn",
    "XGBoost", "LightGBM", "Transformers", "LlamaIndex", "vLLM", "Ollama", "FAISS", "NLP",
    "Docker Compose", "AWS Lambda", "Amazon EC2", "Amazon S3", "Amazon RDS", "Cloudflare", "Istio",
    "GitHub", "GitLab", "Bitbucket", "CircleCI",
    "OpenTelemetry", "Jaeger", "Loki", "Sentry", "Datadog", "Locust",
    "PlatformIO", "STM32CubeIDE", "ESP-IDF", "Vivado",
    "TCP/IP", "UDP", "CoAP", "LoRaWAN", "NFC",
    "Nav2", "MoveIt 2", "RViz", "Isaac Sim",
    "Web3.js", "ethers.js", "Hardhat", "Foundry", "Hyperledger Fabric",
    "Adobe Photoshop", "Adobe Illustrator", "Adobe XD", "Premiere Pro", "After Effects", "DaVinci Resolve",
    "Jira", "Confluence", "Notion", "Miro",
)


def fill(apps, schema_editor):
    technology = apps.get_model("technologies", "Technology")
    saved = {name.lower() for name in technology.objects.values_list("name", flat=True)}
    technology.objects.bulk_create([technology(name=name) for name in NAMES if name.lower() not in saved])


class Migration(migrations.Migration):
    dependencies = [("technologies", "0002_fill_technologies")]

    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
