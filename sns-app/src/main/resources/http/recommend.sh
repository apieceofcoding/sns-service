#!/bin/bash
set -eu
BASE_URL="http://localhost:8080"

echo "추천 피드 조회 (로그인 쿠키 필요)"
curl -fsS -b cookies.txt "${BASE_URL}/api/v1/recommend"
