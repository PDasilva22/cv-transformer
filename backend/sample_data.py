"""
Datos de ejemplo para preview del CV Harvard
"""
SAMPLE_CV = {
    "personal": {
        "nombre": "Elena García Martínez",
        "email": "elena.garcia@email.com",
        "telefono": "+34 600 111 222",
        "ubicacion": "Málaga, España",
        "linkedin": "linkedin.com/in/elenagarcia",
        "github": "github.com/elenadev",
        "web": "elenagarcia.dev",
        "idioma_cv": "es",
    },
    "resumen": "Ingeniera de Software Senior con más de 7 años de experiencia en desarrollo full-stack y liderazgo técnico. Especializada en arquitecturas cloud-native con AWS y Kubernetes. Apasionada por el clean code, las metodologías ágiles y el mentoring de equipos junior. He liderado migraciones a microservicios que redujeron costes de infraestructura en un 45%.",
    "experiencia": [
        {
            "empresa": "TechGlobal Solutions",
            "cargo": "Lead Software Engineer",
            "fechas": "2022 - Presente",
            "ubicacion": "Málaga",
            "descripcion": "Liderazgo técnico de equipo de 8 desarrolladores en plataforma SaaS con 2M+ usuarios. Arquitectura de microservicios en AWS EKS con Go y Python.",
            "logros": [
                "Reduje latencia de API en un 65% mediante optimización de queries y caching con Redis",
                "Implementé CI/CD con GitHub Actions reduciendo tiempo de deploy de 2h a 8min",
                "Lideré migración de monolito a microservicios ahorrando 200K€/año en infraestructura",
                "Mentoricé a 5 desarrolladores junior que promocionaron a mid-level en 12 meses",
            ],
        },
        {
            "empresa": "StartupFintech",
            "cargo": "Senior Backend Developer",
            "fechas": "2019 - 2022",
            "ubicacion": "Barcelona (remoto)",
            "descripcion": "Desarrollo de API REST con FastAPI procesando 5M+ requests/día. Integración con pasarelas de pago y APIs bancarias PSD2.",
            "logros": [
                "Diseñé sistema de detección de fraude con ML reduciendo chargebacks en un 80%",
                "Automaticé procesos KYC reduciendo tiempo de verificación de 48h a 15min",
                "Implementé arquitectura event-driven con Kafka procesando 1M+ eventos/día",
            ],
        },
        {
            "empresa": "DigitalAgency",
            "cargo": "Full Stack Developer",
            "fechas": "2017 - 2019",
            "ubicacion": "Valencia",
            "descripcion": "Desarrollo full-stack con React y Django para clientes del sector retail y healthcare.",
            "logros": [
                "Desarrollé dashboard analytics que aumentó retención de clientes en un 30%",
                "Migré 12 proyectos legacy a arquitecturas modernas con Docker",
            ],
        },
    ],
    "educacion": [
        {
            "institucion": "Universidad Politécnica de Málaga",
            "titulo": "Máster en Ingeniería Informática",
            "campo": "Sistemas Distribuidos",
            "fechas": "2015 - 2017",
            "notas": "Matrícula de Honor en el TFM",
        },
        {
            "institucion": "Universidad de Valencia",
            "titulo": "Grado en Ingeniería Informática",
            "campo": "",
            "fechas": "2011 - 2015",
            "notas": "Premio extraordinario fin de carrera",
        },
    ],
    "habilidades": [
        "Python", "Go", "TypeScript", "React", "FastAPI", "Django",
        "AWS (EKS, Lambda, S3, RDS)", "Kubernetes", "Docker", "Terraform",
        "PostgreSQL", "MongoDB", "Redis", "Kafka", "GitHub Actions",
        "Git", "Linux", "Agile/Scrum",
    ],
    "idiomas": [
        "Español (nativo)",
        "Inglés (C2 — Proficiency)",
        "Francés (B1)",
    ],
    "certificaciones": [
        "AWS Solutions Architect Professional (2023)",
        "CKAD: Certified Kubernetes Application Developer (2022)",
        "HashiCorp Terraform Associate (2021)",
    ],
    "proyectos": [],
}
