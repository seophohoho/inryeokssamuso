from django.db import migrations

NAMES = (
    "Python", "Java", "Kotlin", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Rust", "Swift", "Dart", "PHP",
    "Ruby", "Scala", "R", "Lua", "SQL", "Shell", "HTML", "CSS",
    "React", "Next.js", "Vue", "Nuxt", "Angular", "Svelte", "Redux", "Vite", "Tailwind CSS", "Three.js", "WebGL",
    "WebRTC", "WebSocket", "Phaser", "D3.js", "Figma",
    "Android", "iOS", "Jetpack Compose", "SwiftUI", "Flutter", "React Native",
    "Spring Boot", "Spring Security", "JPA", "QueryDSL", "Django", "Django REST Framework", "FastAPI", "Flask",
    "Node.js", "Express", "NestJS", "Colyseus", "GraphQL", "gRPC", "Celery",
    "MySQL", "PostgreSQL", "MariaDB", "Oracle", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
    "DynamoDB", "InfluxDB", "Firebase", "Supabase", "Neo4j",
    "Kafka", "RabbitMQ", "Spark", "Hadoop", "Flink", "Airflow", "dbt", "Hive", "BigQuery", "Snowflake", "Tableau",
    "Pandas", "NumPy", "scikit-learn", "PyTorch", "TensorFlow", "Keras", "Hugging Face", "LangChain", "LangGraph",
    "RAG", "LLM", "MLflow", "ONNX", "TensorRT", "YOLO", "OpenCV", "MediaPipe", "pgvector",
    "Docker", "Kubernetes", "Helm", "Terraform", "Ansible", "AWS", "GCP", "Azure", "Nginx", "Linux", "Git",
    "GitHub Actions", "GitLab CI", "Jenkins", "Argo CD", "Prometheus", "Grafana", "ELK Stack", "JMeter", "k6",
    "Unity", "Unreal Engine", "Blender",
    "Embedded C", "Assembly", "Embedded Linux", "Linux Device Driver", "Yocto", "RTOS", "FreeRTOS", "Zephyr",
    "Arduino", "Raspberry Pi", "STM32", "ESP32", "NVIDIA Jetson", "ARM Cortex-M", "FPGA", "Verilog", "SystemVerilog",
    "VHDL", "UART", "SPI", "I2C", "CAN", "Modbus", "MQTT", "Bluetooth LE", "Zigbee", "LoRa", "PLC", "AUTOSAR", "Qt",
    "MATLAB", "Simulink", "ROS", "ROS 2", "Gazebo", "SLAM", "LiDAR",
    "Solidity", "Ethereum",
)


def fill(apps, schema_editor):
    technology = apps.get_model("technologies", "Technology")
    saved = {name.lower() for name in technology.objects.values_list("name", flat=True)}
    technology.objects.bulk_create([technology(name=name) for name in NAMES if name.lower() not in saved])


class Migration(migrations.Migration):
    dependencies = [("technologies", "0001_initial")]

    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
