# SNS 추천 서비스

추천은 네 단계로 나뉩니다. 후보 수집, 순위 매기기, 결과 저장, 평가입니다.

| 프로세스 | 하는 일 |
|---|---|
| `sns-recommend-event-worker` | SNS DB의 행동을 읽어 `user_events`에 저장 |
| `sns-recommend-embedding-worker` | SNS DB의 글 본문을 Ollama로 임베딩해 `post_embeddings`에 저장 |
| `sns-recommend-worker` | 방금 활동했거나 추천을 기다리는 사용자의 목록을 만들어 Redis에 저장 |
| `sns-recommend train` | 순위 모델을 다시 학습. A/B 실험에서 이긴 모델만 교체 |
| `uvicorn sns_recommend.api:app` | 저장된 추천 목록 조회와 서빙 기록. 모델을 호출하지 않음 |

실행 명령은 [전체 실습 가이드](../README.md)를 따릅니다.
