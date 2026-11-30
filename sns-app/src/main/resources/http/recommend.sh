#!/bin/bash

echo "추천 피드 조회 (로그인 쿠키 필요)"
curl -fsS -b cookies.txt "http://localhost:8080/api/v1/recommend"
