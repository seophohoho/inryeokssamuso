import type { Technology } from "@shared/types/contracts";

const categories: Record<string, string[]> = {
  "프로그래밍 언어": ["Python", "Java", "Kotlin", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Rust", "Swift", "Dart", "PHP", "Ruby", "Scala", "R", "Lua", "SQL", "Shell"],
  "프론트엔드·디자인": ["HTML", "CSS", "React", "Next.js", "Vue", "Nuxt", "Angular", "Svelte", "Redux", "Vite", "Tailwind CSS", "D3.js", "Figma"],
  "게임·그래픽": ["Three.js", "WebGL", "Phaser", "Unity", "Unreal Engine", "Blender"],
  "실시간 통신": ["WebRTC", "WebSocket"],
  "모바일": ["Android", "iOS", "Jetpack Compose", "SwiftUI", "Flutter", "React Native"],
  "백엔드·API": ["Spring Boot", "Spring Security", "JPA", "QueryDSL", "Django", "Django REST Framework", "FastAPI", "Flask", "Node.js", "Express", "NestJS", "Colyseus", "GraphQL", "gRPC", "Celery"],
  "데이터베이스·검색": ["MySQL", "PostgreSQL", "MariaDB", "Oracle", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Cassandra", "DynamoDB", "InfluxDB", "Firebase", "Supabase", "Neo4j", "pgvector"],
  "데이터 엔지니어링·분석": ["Kafka", "RabbitMQ", "Spark", "Hadoop", "Flink", "Airflow", "dbt", "Hive", "BigQuery", "Snowflake", "Tableau", "Pandas", "NumPy"],
  "AI·머신러닝": ["scikit-learn", "PyTorch", "TensorFlow", "Keras", "Hugging Face", "LangChain", "LangGraph", "RAG", "LLM", "MLflow", "ONNX", "TensorRT", "YOLO", "OpenCV", "MediaPipe"],
  "클라우드·인프라": ["Docker", "Kubernetes", "Helm", "Terraform", "Ansible", "AWS", "GCP", "Azure", "Nginx", "Linux"],
  "버전 관리·CI/CD": ["Git", "GitHub Actions", "GitLab CI", "Jenkins", "Argo CD"],
  "모니터링·성능 테스트": ["Prometheus", "Grafana", "ELK Stack", "JMeter", "k6"],
  "임베디드·하드웨어": ["Embedded C", "Assembly", "Embedded Linux", "Linux Device Driver", "Yocto", "RTOS", "FreeRTOS", "Zephyr", "Arduino", "Raspberry Pi", "STM32", "ESP32", "NVIDIA Jetson", "ARM Cortex-M", "FPGA", "Verilog", "SystemVerilog", "VHDL"],
  "통신·IoT": ["UART", "SPI", "I2C", "CAN", "Modbus", "MQTT", "Bluetooth LE", "Zigbee", "LoRa"],
  "산업 제어·로보틱스": ["PLC", "AUTOSAR", "Qt", "MATLAB", "Simulink", "ROS", "ROS 2", "Gazebo", "SLAM", "LiDAR"],
  "블록체인": ["Solidity", "Ethereum"],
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
