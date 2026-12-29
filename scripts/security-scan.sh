#!/bin/bash
set -e

echo "=== Vantar Security & Dependency Scan ==="

echo "1. SAST Scanning with Bandit (Python)"
bandit -r backend/app backend/scripts -ll

echo "2. Dependency Scanning with pip-audit"
cd backend
pip-audit
cd ..

echo "3. Frontend Dependency Scanning"
cd frontend
npm audit
cd ..

echo "4. Container Vulnerability Scanning with Trivy"
# Note: Requires trivy to be installed locally
echo "Scanning API image..."
trivy image vantar-api:latest || echo "Trivy not found or image not built. Run 'docker compose build' first and install Trivy."
echo "Scanning Worker image..."
trivy image vantar-worker:latest || echo "Trivy not found or image not built."

echo "=== Scans Complete ==="
