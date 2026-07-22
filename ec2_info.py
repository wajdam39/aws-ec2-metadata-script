#!/usr/bin/env python3

import os
import requests
import boto3

# ==========================================
# KONFIGURACJA S3 Z DANYCH ZADANIA
# ==========================================
S3_BUCKET_NAME = "applicant-task"
S3_FOLDER = "instance-145"
REGION_NAME = "eu-central-1"  # Domyślny region dla tego środowiska


def get_imds_token():
    """Pobiera token autoryzacyjny dla IMDSv2."""
    url = "http://169.254.169.254/latest/api/token"
    headers = {"X-aws-ec2-metadata-token-ttl-seconds": "21600"}
    try:
        response = requests.put(url, headers=headers, timeout=2)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Błąd podczas pobierania tokenu IMDSv2: {e}")
        return None


def get_metadata(token, path):
    """Pobiera konkretne dane z EC2 Metadata API."""
    url = f"http://169.254.169.254/latest/meta-data/{path}"
    headers = {"X-aws-ec2-metadata-token": token}
    try:
        response = requests.get(url, headers=headers, timeout=2)
        if response.status_code == 200:
            return response.text
        return "N/A"
    except requests.RequestException:
        return "Error"


def get_os_info():
    """Parsuje /etc/os-release w celu wyciągnięcia nazwy i wersji systemu."""
    os_name, os_version = "Unknown", "Unknown"
    try:
        with open("/etc/os-release", "r") as f:
            for line in f:
                if line.startswith("NAME="):
                    os_name = line.strip().split("=")[1].strip('"')
                elif line.startswith("VERSION="):
                    os_version = line.strip().split("=")[1].strip('"')
    except Exception as e:
        print(f"Błąd czytania /etc/os-release: {e}")
    return f"{os_name} {os_version}"


def get_shell_users():
    """Zwraca listę użytkowników posiadających dostęp do sh lub bash."""
    users = []
    try:
        with open("/etc/passwd", "r") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) >= 7:
                    user = parts[0]
                    shell = parts[-1]
                    if shell.endswith("bash") or shell.endswith("sh"):
                        users.append(user)
    except Exception as e:
        print(f"Błąd czytania /etc/passwd: {e}")
    return users


def main():
    print("Zbieranie metadanych instancji EC2...")

    # 1. Pobranie tokena oraz metadanych przez IMDSv2
    token = get_imds_token()
    if not token:
        print("Brak tokenu IMDSv2 – przerywanie.")
        return

    instance_id = get_metadata(token, "instance-id")
    public_ip = get_metadata(token, "public-ipv4")
    private_ip = get_metadata(token, "local-ipv4")

    sg_raw = get_metadata(token, "security-groups")
    security_groups = (
        sg_raw.split("\n") if sg_raw not in ["N/A", "Error"] else []
    )

    # 2. Pobranie danych o OS oraz użytkownikach
    os_info = get_os_info()
    shell_users = get_shell_users()

    # 3. Formatowanie wynikowego tekstu
    content = (
        f"Instance ID: {instance_id}\n"
        f"Public IP: {public_ip}\n"
        f"Private IP: {private_ip}\n"
        f"Security Groups: {', '.join(security_groups)}\n"
        f"Operating System: {os_info}\n"
        f"Users: {', '.join(shell_users)}\n"
    )

    filename = "ec2_info.txt"

    # 4. Zapis pliku lokalnie
    with open(filename, "w") as f:
        f.write(content)
    print(f"Zapisano dane do pliku lokalnego: {filename}")

    # 5. Wysyłka do S3 pod ścieżkę s3://applicant-task/instance-145/ec2_info.txt
    s3_key = f"{S3_FOLDER}/{filename}"
    print(
        f"Wysyłanie do S3: s3://{S3_BUCKET_NAME}/{s3_key} (region: {REGION_NAME})..."
    )

    try:
        s3 = boto3.client("s3", region_name=REGION_NAME)
        s3.upload_file(filename, S3_BUCKET_NAME, s3_key)
        print("Upload zakończony sukcesem!")
    except Exception as e:
        print(f"Błąd podczas uploadu na S3: {e}")


if __name__ == "__main__":
    main()
