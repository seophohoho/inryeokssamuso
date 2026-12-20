from django.db import migrations

ALIASES = (
    ("ES", "Elasticsearch"), ("Golang", "Go"), ("JS", "JavaScript"), ("K8s", "Kubernetes"),
    ("NodeJS", "Node.js"), ("Postgres", "PostgreSQL"), ("TS", "TypeScript"), ("Vue.js", "Vue"),
    ("검색 증강 생성", "RAG"), ("고랭", "Go"), ("깃", "Git"), ("노드", "Node.js"),
    ("대규모 언어 모델", "LLM"), ("도커", "Docker"), ("랭체인", "LangChain"), ("레디스", "Redis"),
    ("리액트", "React"), ("뷰", "Vue"), ("사이킷런", "scikit-learn"), ("생성형 AI", "LLM"),
    ("스위프트", "Swift"), ("스파크", "Spark"), ("씨플러스플러스", "C++"), ("아마존 웹 서비스", "AWS"),
    ("에어플로우", "Airflow"), ("엘라스틱서치", "Elasticsearch"), ("웹소켓", "WebSocket"),
    ("유니티", "Unity"), ("자바", "Java"), ("자바스크립트", "JavaScript"), ("장고", "Django"),
    ("카프카", "Kafka"), ("코틀린", "Kotlin"), ("쿠버네티스", "Kubernetes"),
    ("타입스크립트", "TypeScript"), ("텐서플로", "TensorFlow"), ("파이썬", "Python"),
    ("파이토치", "PyTorch"), ("판다스", "Pandas"), ("페이저", "Phaser"),
    ("포스트그레스", "PostgreSQL"), ("플러터", "Flutter"), ("피그마", "Figma"),
    ("ReactJS", "React"), ("RN", "React Native"), ("Next", "Next.js"), ("Node", "Node.js"),
    ("ExpressJS", "Express"), ("NuxtJS", "Nuxt"), ("Nuxt3", "Nuxt"), ("Vue3", "Vue"),
    ("Spring", "Spring Boot"), ("DRF", "Django REST Framework"), ("sklearn", "scikit-learn"),
    ("Python3", "Python"), ("Tailwind", "Tailwind CSS"), ("EC2", "Amazon EC2"),
    ("S3", "Amazon S3"), ("Lambda", "AWS Lambda"), ("Unity3D", "Unity"), ("ELK", "ELK Stack"),
    ("스프링", "Spring Boot"), ("스프링부트", "Spring Boot"), ("몽고디비", "MongoDB"),
    ("몽고", "MongoDB"), ("마이에스큐엘", "MySQL"), ("포스트그레SQL", "PostgreSQL"),
    ("젠킨스", "Jenkins"), ("테라폼", "Terraform"), ("안드로이드", "Android"), ("아이폰", "iOS"),
    ("리눅스", "Linux"), ("러스트", "Rust"), ("아두이노", "Arduino"), ("라즈베리파이", "Raspberry Pi"),
    ("깃허브", "GitHub"), ("깃랩", "GitLab"), ("애저", "Azure"), ("람다", "AWS Lambda"),
    ("케라스", "Keras"), ("허깅페이스", "Hugging Face"), ("그라파나", "Grafana"),
    ("프로메테우스", "Prometheus"), ("포토샵", "Adobe Photoshop"),
    ("일러스트레이터", "Adobe Illustrator"), ("마이바티스", "MyBatis"), ("익스프레스", "Express"),
    ("테일윈드", "Tailwind CSS"), ("노드제이에스", "Node.js"), ("씨샵", "C#"),
    ("플라스크", "Flask"), ("넥스트", "Next.js"), ("스벨트", "Svelte"), ("솔리디티", "Solidity"),
    ("이더리움", "Ethereum"), ("그래프QL", "GraphQL"), ("도커 컴포즈", "Docker Compose"),
    ("패스트API", "FastAPI"), ("언리얼", "Unreal Engine"), ("리액트네이티브", "React Native"),
    ("오픈CV", "OpenCV"),
)


def seed(apps, schema_editor):
    technology = apps.get_model("technologies", "Technology")
    alias = apps.get_model("technologies", "TechnologyAlias")
    technologies = {item.name: item for item in technology.objects.all()}
    saved = {value.lower() for value in alias.objects.values_list("alias", flat=True)}
    rows = []
    for name, target in ALIASES:
        if target not in technologies or name.lower() in saved:
            continue
        saved.add(name.lower())
        rows.append(alias(technology=technologies[target], alias=name))
    alias.objects.bulk_create(rows)


class Migration(migrations.Migration):

    dependencies = [
        ('technologies', '0004_aws_technologies'),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
