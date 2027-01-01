# SNS 추천 서비스

추천은 네 단계로 나뉩니다. 후보 수집, 순위 매기기, 결과 저장, 평가입니다.

| 프로세스 | 하는 일 |
|---|---|
| `sns-recommend-event-worker` | SNS DB의 행동을 읽어 `user_events`에 저장 |
| `sns-recommend-embedding-worker` | SNS DB의 글 본문을 Ollama로 임베딩해 `post_embeddings`에 저장 |
| `sns-recommend-feed-worker` | 방금 활동했거나 추천을 기다리는 사용자의 목록을 만들어 Redis에 저장 |
| `sns-recommend train` | 순위 모델을 다시 학습. A/B 실험에서 이긴 모델만 교체 |
| `uvicorn sns_recommend.api:app` | 저장된 추천 목록 조회와 서빙 기록. 모델을 호출하지 않음 |

코드는 기능별 패키지로 나뉘어 있습니다. 모두 `src/sns_recommend/`에 있습니다.

| 패키지 | 내용 | 만드는 단원 |
|---|---|---|
| `events/` | 사용자의 행동을 추천 DB로 옮기는 이벤트 worker와 커서 | part-2 |
| `embedding/` | 글을 벡터로 바꿔 저장하는 임베딩 worker | part-3 |
| `ranker/` | 학습 데이터, 순위 모델, 학습, 추론 | part-4, part-5 |
| `serving/` | 후보 수집, 추천 목록 생성과 저장, 피드 worker | part-5 |
| `experiments/` | A/B 실험의 그룹, 노출 기록, 판정 | part-6 |
| `commands/` | `sns-recommend` 명령 | part-1부터 |

여러 패키지에서 함께 쓰는 `config.py`, `db.py`, `source.py`와 실행 시작점인 `cli.py`, `api.py`는 패키지 밖에 있습니다.

실행 명령은 [전체 실습 가이드](../README.md)를 따릅니다.
