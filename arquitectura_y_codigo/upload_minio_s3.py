import os
import json
from minio import Minio

client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)

bucket_name = "lake-bronze"

if not client.bucket_exists(bucket_name):
    client.make_bucket(bucket_name)

policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"AWS": ["*"]},
            "Action": ["s3:GetObject"],
            "Resource": [f"arn:aws:s3:::{bucket_name}/*"]
        }
    ]
}
client.set_bucket_policy(bucket_name, json.dumps(policy))

files = [
    ("2024/enemdu_personas_2024.json", "minio_data/bronze/2024/enemdu_personas_2024.json"),
    ("2024/enemdu_vivienda_2024.json", "minio_data/bronze/2024/enemdu_vivienda_2024.json"),
    ("2025/enemdu_personas_2025.csv", "minio_data/bronze/2025/enemdu_personas_2025.csv"),
    ("2025/enemdu_vivienda_2025.csv", "minio_data/bronze/2025/enemdu_vivienda_2025.csv"),
    ("2026/enemdu_personas_2026.xml", "minio_data/bronze/2026/enemdu_personas_2026.xml"),
    ("2026/enemdu_vivienda_2026.xml", "minio_data/bronze/2026/enemdu_vivienda_2026.xml")
]

for obj_name, file_path in files:
    if os.path.exists(file_path):
        print(f"Subiendo {obj_name} a S3...")
        client.fput_object(bucket_name, obj_name, file_path)

print("Subida a S3 completada y politica aplicada!")
