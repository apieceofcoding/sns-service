#!/bin/bash
set -eu
BASE_URL="http://localhost:8080"

echo "클릭 기록 (로그인 쿠키 필요)"
curl -fsS -b cookies.txt -X POST "${BASE_URL}/api/v1/post_actions" \
  -H 'Content-Type: application/json' \
  -d '{"action":"CLICK","postId":4}'
