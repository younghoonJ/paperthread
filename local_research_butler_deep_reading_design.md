# Local Research Butler 설계 문서

Author: Younghoon Jung  
Purpose: Personal research assistant for deep paper reading and understanding  
Primary goal: 논문을 단순 요약하는 것이 아니라, 구조적으로 읽고, 질문하고, 재구성하고, 깊게 이해하도록 돕는 시스템

---

# 1. 프로젝트 개요

## 1.1 한 줄 설명

**Local Research Butler**는 논문 PDF, 기술 문서, 강의 노트, 블로그 글 등을 로컬 환경에 수집하고, 이를 기반으로 사용자가 논문을 깊이 이해하도록 돕는 개인 연구 보조 시스템이다.

이 시스템의 핵심은 단순 요약이 아니다.

목표는 다음과 같다.

```text
논문 저장
→ 구조 분석
→ 핵심 주장 파악
→ 배경 지식 연결
→ 수식/정의/알고리즘 해석
→ 비판적 질문 생성
→ 재설명
→ 복습 자료 생성
→ 장기 지식베이스화
```

즉, 이 시스템은 “논문을 대신 읽어주는 도구”가 아니라, **논문을 더 잘 읽게 해주는 도구**이다.

---

# 2. 핵심 목표

## 2.1 단순 요약이 아닌 깊은 이해

일반적인 논문 요약기는 보통 다음 정도를 제공한다.

```text
- 이 논문은 무엇을 했는가?
- 핵심 아이디어는 무엇인가?
- 결과는 어떤가?
```

Local Research Butler는 여기서 더 나아가야 한다.

```text
- 이 논문은 어떤 문제의식에서 출발했는가?
- 저자가 당연하게 가정한 배경은 무엇인가?
- 핵심 정의는 무엇이고 왜 필요한가?
- 수식은 어떤 의미를 가지는가?
- 알고리즘의 각 단계는 왜 필요한가?
- 논문의 주장은 어떤 논리 구조를 갖는가?
- 실험 또는 증명은 주장을 충분히 뒷받침하는가?
- 내가 이해하지 못한 부분은 정확히 어디인가?
- 다음에 읽어야 할 자료는 무엇인가?
```

---

# 3. 설계 원칙

## 3.1 Reading-first system

이 시스템은 논문을 “처리”하는 시스템이 아니라, 논문을 “읽는 과정”을 지원하는 시스템이다.

따라서 출력은 단순한 summary가 아니라 다음을 포함해야 한다.

```text
- reading guide
- section-by-section explanation
- concept map
- equation explanation
- argument map
- question list
- self-test
- follow-up reading plan
```

## 3.2 모르는 것을 명시한다

시스템은 논문에 없는 내용을 추측해서 채워 넣으면 안 된다.

반드시 다음을 구분해야 한다.

```text
- 논문에 명시된 내용
- 논문에서 암시되는 내용
- 일반 배경 지식으로 보충한 내용
- 불확실하거나 추가 확인이 필요한 내용
```

## 3.3 이해의 깊이를 단계화한다

논문 이해는 한 번에 끝나지 않는다.

따라서 분석 결과는 다음 단계로 나누는 것이 좋다.

```text
Level 1: 논문이 무엇을 하는지 안다.
Level 2: 문제 설정과 핵심 아이디어를 설명할 수 있다.
Level 3: 수식과 알고리즘을 따라갈 수 있다.
Level 4: 논문의 주장과 근거를 비판적으로 평가할 수 있다.
Level 5: 관련 논문과 연결하고, 자신의 말로 재구성할 수 있다.
```

---

# 4. 주요 사용 시나리오

## 4.1 새 논문을 넣었을 때

입력:

```text
inbox/papers/example.pdf
```

시스템 출력:

```text
vault/papers/example/
  summary.md
  reading_guide.md
  section_notes.md
  equations.md
  concepts.md
  argument_map.md
  questions.md
  self_test.md
  follow_up.md
```

## 4.2 사용자가 질문할 때

예시 질문:

```text
이 논문의 핵심 contribution이 뭐야?

Introduction에서 저자가 문제 삼는 기존 방법의 한계는 뭐야?

Section 3의 수식이 뭘 의미하는지 설명해줘.

이 논문의 논리 구조를 argument map으로 정리해줘.

내가 이 논문을 제대로 이해했는지 확인할 수 있는 질문 만들어줘.

이 논문을 읽기 전에 알아야 할 배경 지식 정리해줘.

이 논문과 관련해서 다음에 읽을 논문 추천해줘.
```

## 4.3 복습할 때

시스템은 논문별로 복습 자료를 제공한다.

```text
- 5분 요약
- 20분 재독 가이드
- 핵심 개념 카드
- 수식 해설
- 예상 질문
- 내가 남긴 질문
- 아직 이해가 약한 부분
```

---

# 5. 전체 아키텍처

```text
                ┌────────────────────┐
                │       Inputs        │
                │ PDF / URL / Notes   │
                └─────────┬──────────┘
                          │
                          ▼
                ┌────────────────────┐
                │   Ingestion Layer   │
                │ parse, clean, hash  │
                └─────────┬──────────┘
                          │
                          ▼
                ┌────────────────────┐
                │  Document Model     │
                │ sections, chunks    │
                └─────────┬──────────┘
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
    ┌──────────────────┐    ┌──────────────────┐
    │  Vector Store    │    │ Metadata DB      │
    │ semantic search  │    │ SQLite/Postgres  │
    └─────────┬────────┘    └─────────┬────────┘
              │                       │
              └───────────┬───────────┘
                          ▼
                ┌────────────────────┐
                │ Reading Workflow    │
                │ guide, explain, QA  │
                └─────────┬──────────┘
                          ▼
                ┌────────────────────┐
                │ Markdown Vault      │
                │ Obsidian-friendly   │
                └────────────────────┘
```

---

# 6. 추천 기술 스택

## 6.1 MVP 기준

| 영역 | 추천 |
|---|---|
| Language | Python |
| CLI | Typer |
| API server | FastAPI (v0.2 이후) |
| Metadata DB | SQLite |
| Vector DB | Chroma |
| PDF parsing | PyMuPDF |
| Markdown output | Jinja2 template |
| LLM | Claude Code CLI |
| Embedding | Chroma local embedding function |
| Vault | Markdown + Obsidian |

MVP 기술 선택 결정:

```text
- Vector DB는 Chroma를 사용한다.
- Chroma 선택 이유: local-first MVP에 적합하고, 별도 서버 운영 없이 embedded/local 실행이 쉽다.
- Qdrant는 대량 문서, network service, concurrent indexing 요구가 생기는 v0.3 이후 후보로 둔다.
- Metadata DB는 SQLite를 사용한다.
- Postgres는 multi-user 또는 network API를 실제로 열 때 migration 후보로 둔다.
- LLM 호출은 사용자의 로컬 `claude` CLI를 통해 수행한다.
- Claude Code CLI 선택 이유: 별도 local LLM 설치 없이 현재 개발 환경에서 바로 사용할 수 있고, MVP 구현 복잡도를 낮춘다.
- Ollama/local model은 v0.2 이후 선택 provider 후보로 둔다.
- Embedding은 Chroma의 local embedding function을 기본값으로 사용한다.
- OpenAI embedding은 별도 cloud consent 설계가 필요한 v0.2 이후 후보로 둔다.
- MVP v0.1은 CLI-only이다.
- FastAPI server는 attack surface를 줄이기 위해 v0.2 이후로 미룬다.
```

MVP v0.1의 실행 모드는 **Claude Code CLI 기반 local tool orchestration**이다.

```text
Default:
- LLM provider: Claude Code CLI (`claude`)
- Embedding provider: Chroma local embedding function
- Network/API usage: delegated to the user's existing Claude Code CLI configuration

Deferred:
- Direct OpenAI API integration, Ollama provider support, and remote LLM endpoints are v0.2+ planned features.
- App-managed cloud consent audit is not part of MVP v0.1.
```

선택 기준:

```text
- Claude Code CLI:
  - 장점: 현재 개발 환경에서 바로 호출 가능하고, 별도 local model 설치가 필요 없다.
  - 단점: Claude Code CLI 설정과 인증 상태에 의존한다.

- Ollama/local model:
  - 장점: 완전 local 실행이 가능하다.
  - 단점: 모델 설치, 하드웨어 요구사항, 품질 튜닝이 MVP 범위를 키운다.
```

따라서 MVP v0.1은 Claude Code CLI 호출을 기본으로 한다.
Ollama, direct OpenAI API, remote LLM endpoint, cloud consent audit은 v0.2 이후 planned 기능이다.

Claude Code CLI runtime check:

```text
- CLI command 시작 시 `claude` executable 존재 여부를 확인한다.
- `claude`가 없으면 workflow를 시작하지 않고 Claude Code CLI 설치 및 로그인 안내를 출력한다.
- `claude -p` smoke test가 실패하면 인증/권한 문제로 보고 document status를 변경하지 않는다.
- Claude Code CLI 호출 timeout은 agent별로 설정하며 기본값은 300초이다.
- health check 실패는 document status를 변경하지 않는다.
```

외부 API 전송 동의 정책 (v0.2 planned):

```text
- MVP v0.1은 app-level cloud provider integration을 직접 제공하지 않는다.
- Claude Code CLI 사용에 따른 데이터 전송과 인증은 사용자의 Claude Code CLI 설정을 따른다.
- Direct OpenAI API, OpenAI embedding, remote Ollama, app-managed cloud consent audit은 MVP 범위가 아니다.
- cloud provider support를 구현하기 전에 별도 cloud_consent_design.md에서 consent, audit, expiry, cross-document validation을 닫는다.
- 이 문서에서는 v0.2 cloud behavior를 구현 계약으로 다루지 않는다.
```

## 6.2 초기에는 복잡한 agent framework를 피한다

처음부터 LangGraph, CrewAI, AutoGen 같은 것을 붙이지 않아도 된다.

초기 구현은 명시적인 함수 파이프라인으로 충분하다.

```text
ingest_pdf()
parse_sections()
chunk_document()
index_chunks()
generate_reading_guide()
generate_section_notes()
generate_equation_notes()
generate_argument_map()
generate_questions()
write_markdown()
```

이후 workflow가 복잡해지면 graph-based orchestration을 붙일 수 있다.

---

# 7. 디렉터리 구조

```text
research-butler/
  README.md
  pyproject.toml
  .env

  config/
    settings.yaml
    prompts.yaml
    reading_levels.yaml

  inbox/
    papers/
    urls.txt
    notes/

  data/
    raw/        # 원본 PDF 영구 보존
    parsed/
    chunks/
    db/
      metadata.sqlite
    vector/
      chroma/

  vault/
    papers/
    concepts/
    reading_guides/
    literature_maps/
    questions/
    reviews/

  src/
    research_butler/
      __init__.py

      app/
        cli.py
        api.py

      ingestion/
        file_watcher.py
        pdf_loader.py
        url_loader.py
        markdown_loader.py
        dedup.py

      parsing/
        text_cleaner.py
        section_detector.py
        chunker.py
        reference_extractor.py
        equation_extractor.py

      storage/
        metadata_db.py
        document_store.py
        vector_store.py

      reading/
        reading_workflow.py
        reading_state.py
        reading_level.py

      agents/
        base.py
        summary_agent.py
        reading_guide_agent.py
        section_explainer_agent.py
        equation_explainer_agent.py
        concept_agent.py
        argument_agent.py
        skeptic_agent.py
        question_agent.py
        self_test_agent.py
        followup_agent.py
        writer_agent.py

      templates/
        paper_index.md
        summary.md
        reading_guide.md
        section_notes.md
        equations.md
        concepts.md
        argument_map.md
        questions.md
        self_test.md
        follow_up.md

      evals/
        understanding_checklist.py
        groundedness_check.py
        quality_score.py

  tests/
    test_pdf_loader.py
    test_section_detector.py
    test_chunker.py
    test_metadata_db.py
    test_reading_workflow.py
```

---

# 8. 데이터 모델

## 8.1 Document

```python
@dataclass
class Document:
    id: str
    source_type: str  # pdf, url, markdown
    title: str
    authors: list[str]
    source_path: str | None
    source_url: str | None
    content_hash: str
    imported_at: datetime
    status: str
    # imported, parsed, sectioned, chunked, indexed,
    # summarized, guided, explained, questioned,
    # self_tested, written, failed
```

## 8.2 Section

```python
@dataclass
class Section:
    id: str
    document_id: str
    title: str
    level: int
    order: int
    text: str
    page_start: int | None
    page_end: int | None
```

## 8.3 Chunk

```python
@dataclass
class Chunk:
    id: str
    document_id: str
    section_id: str | None
    chunk_index: int
    text: str
    token_count: int
    page_start: int | None
    page_end: int | None
    metadata: dict
```

## 8.4 ReadingArtifact

```python
@dataclass
class ReadingArtifact:
    id: str
    document_id: str
    artifact_type: str
    # summary, reading_guide, section_notes,
    # equations, concepts, argument_map,
    # questions, self_test, follow_up
    path: str
    created_at: datetime
    model_name: str
    prompt_version: str
```

## 8.5 ReadingQuestion

```python
@dataclass
class ReadingQuestion:
    id: str
    document_id: str
    section_id: str | None
    question: str
    question_type: str
    # clarification, conceptual, mathematical,
    # critical, connection, implementation, follow_up
    status: str
    # open, answered, deferred
    answer: str | None
```

## 8.6 Concept

```python
@dataclass
class Concept:
    id: str
    name: str
    aliases: list[str]
    description: str
    source_document_ids: list[str]
    related_concepts: list[str]
    confidence: str
```

Concept evolution 정책:

```text
- Cross-document concept linking and concept_revision are v0.3 knowledge base features, not MVP v0.1 requirements.
- MVP v0.1 may extract per-document concepts only.
- concept description은 여러 논문에서 발전할 수 있으므로 overwrite하지 않는다.
- 새 논문이 기존 concept의 정의나 설명을 바꾸면 concept_revision을 추가한다.
- concept_revision은 concept_id, source_document_id, description, evidence_location, created_at을 가진다.
- concept의 current description은 가장 최근 revision을 요약하되, source별 revision provenance를 유지한다.
- document deletion은 해당 document가 만든 concept_revision을 inactive로 표시하고,
  다른 문서의 revision은 유지한다.
- concept search는 active source document를 하나 이상 가진 concept만 반환한다.
- concept의 모든 source document가 soft-deleted/trash 상태이면 해당 concept는 검색 결과에서 숨긴다.
```

---

# 9. SQLite 스키마 초안

```sql
CREATE TABLE documents (
    id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    title TEXT,
    authors_json TEXT,
    source_path TEXT,
    source_url TEXT,
    content_hash TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    deleted_at TEXT
);

CREATE TABLE sections (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    title TEXT NOT NULL,
    level INTEGER NOT NULL,
    section_order INTEGER NOT NULL,
    text TEXT NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    section_id TEXT,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    token_count INTEGER,
    page_start INTEGER,
    page_end INTEGER,
    metadata_json TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id),
    FOREIGN KEY(section_id) REFERENCES sections(id)
);

CREATE TABLE artifacts (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    artifact_type TEXT NOT NULL,
    path TEXT NOT NULL,
    model_name TEXT,
    prompt_version TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE annotation_overlays (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    annotation_hash TEXT NOT NULL,
    source_path TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    metadata_json TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE reading_questions (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    section_id TEXT,
    question TEXT NOT NULL,
    question_type TEXT NOT NULL,
    status TEXT NOT NULL,
    answer TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id),
    FOREIGN KEY(section_id) REFERENCES sections(id)
);

CREATE TABLE concepts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    aliases_json TEXT,
    description TEXT,
    related_concepts_json TEXT,
    confidence TEXT
);

CREATE TABLE document_concepts (
    document_id TEXT NOT NULL,
    concept_id TEXT NOT NULL,
    relevance_score REAL,
    PRIMARY KEY(document_id, concept_id)
);
```

MVP concept dedup 정책:

```text
- MVP v0.1은 per-document concept extraction만 수행한다.
- 두 document version에서 같은 이름의 concept가 추출되어도 자동 merge하지 않는다.
- document_concepts는 document version별로 독립 유지한다.
- cross-document concept deduplication은 v0.3 knowledge base phase에서 처리한다.
```

SQLite 백업 및 무결성 정책:

```text
- SQLite는 WAL mode를 사용한다.
- schema migration, cascade delete, bulk re-index 전에는 metadata.sqlite를 timestamped backup으로 복사한다.
- backup 위치는 data/db/backups/이다.
- destructive command 실행 전후에 PRAGMA integrity_check를 수행한다.
- integrity_check 실패 시 작업을 중단하고 마지막 정상 backup에서 restore하도록 안내한다.
- soft-delete 기준 시각은 SQLite documents.deleted_at이다.
- `cleanup --trash`는 deleted_at 기준 7일이 지난 항목만 삭제한다.
- file mtime이나 last access time은 purge 기준으로 사용하지 않는다.
- soft-delete cascade는 SQLite transaction과 filesystem recovery journal을 함께 사용한다.
- MVP v0.1의 soft-delete cascade는 delete command 안에서 synchronous로 실행한다.
- background delete worker는 MVP 범위가 아니다.
- 삭제 시작 시 data/trash/{doc_id}/delete_journal.json에 이동 대상 파일 목록과 상태를 기록한다.
- SQLite metadata 상태 변경은 transaction으로 처리한다.
- 파일 이동 중 crash가 발생하면 다음 실행 시 delete_journal.json을 읽어 pending move를 재개하거나 rollback한다.
- journal이 complete 상태가 되기 전에는 문서 상태를 deleted_pending_purge로 확정하지 않는다.
- permanent purge 성공 후 delete_journal.json은 data/trash_audit/{doc_id}/에 30일 보존한다.
- 30일이 지난 journal audit file은 `cleanup --trash-audit`으로 삭제한다.
```

---

# 10. 논문 읽기 Workflow

## 10.1 기본 Workflow

```text
IngestDocument
  ↓
ParseDocument
  ↓
DetectSections
  ↓
ChunkDocument
  ↓
IndexDocument
  ↓
GenerateInitialSummary
  ↓
GenerateReadingGuide
  ↓
ExplainSections
  ↓
ExtractAndExplainConcepts
  ↓
ExtractAndExplainEquations
  ↓
BuildArgumentMap
  ↓
GenerateCriticalQuestions
  ↓
GenerateSelfTest
  ↓
GenerateFollowUpReadingPlan
  ↓
WriteMarkdownVault
```

## 10.2 상태 기반 처리

문서는 단계별 상태를 가져야 한다.

```text
imported
  → parsed
  → sectioned
  → chunked
  → indexed
  → summarized
  → guided
  → explained
  → questioned
  → self_tested
  → written
```

이렇게 하면 중간에 실패해도 다시 시작할 수 있다.

Canonical document status:

```text
imported, parsed, sectioned, chunked, indexed,
summarized, guided, explained, questioned,
self_tested, written, failed
```

상태 전이는 위 순서로만 진행한다. 실패 시 어느 단계에서든 `failed`로 이동할 수 있고,
재시작 시 마지막 성공 상태 다음 단계부터 재개한다.

---

# 11. Agent 구성

## 11.1 Summary Agent

목적:

```text
논문의 전체 그림을 빠르게 파악한다.
```

출력:

```markdown
## TL;DR

## Problem

## Key Idea

## Method

## Results

## Limitations

## Why this paper matters
```

주의:

```text
- 너무 짧게 압축하지 않는다.
- 핵심 개념을 삭제하지 않는다.
- 논문이 말하지 않은 배경을 논문 주장처럼 쓰지 않는다.
```

---

## 11.2 Reading Guide Agent

목적:

```text
논문을 어떤 순서와 관점으로 읽어야 하는지 안내한다.
```

출력:

```markdown
# Reading Guide

## Before Reading

### Required background
### Terms to know
### Questions to keep in mind

## During Reading

### Section-by-section reading goals
### What to focus on
### What can be skimmed first

## After Reading

### What you should be able to explain
### What to revisit
```

이 agent는 특히 중요하다.

논문을 무작정 요약하지 않고, 사용자가 실제로 읽을 때 집중할 지점을 제공한다.

---

## 11.3 Section Explainer Agent

목적:

```text
각 section의 역할과 내용을 설명한다.
```

출력:

```markdown
# Section Notes

## 1. Introduction

### Role of this section
### Main points
### Key assumptions
### Important sentences
### Questions

## 2. Related Work

### Role of this section
### Main points
### Relationship to prior work
### Questions

...
```

중요한 점:

```text
각 section을 독립적으로 요약하는 것이 아니라,
논문 전체 구조 안에서 이 section이 무슨 역할을 하는지 설명해야 한다.
```

---

## 11.4 Concept Agent

목적:

```text
논문 이해에 필요한 핵심 개념을 추출하고 설명한다.
```

출력:

```markdown
# Concept Map

## Core Concepts

### Concept A
- Definition:
- Why it appears:
- How it connects to the paper:
- Related concepts:
- Confusing points:

### Concept B
...
```

개념 설명은 다음 세 수준으로 나누면 좋다.

```text
1. intuitive explanation
2. technical definition
3. role in this paper
```

---

## 11.5 Equation Explainer Agent

목적:

```text
논문의 수식, 정의, 알고리즘을 이해 가능한 형태로 재설명한다.
```

출력:

```markdown
# Equation Notes

## Equation 1

### Original form

### Variables

### Intuition

### Step-by-step interpretation

### Where it is used

### Common misunderstandings

### What to verify
```

수식에 대해서는 다음을 강제한다.

```text
- 변수의 의미를 명확히 설명한다.
- 수식이 등장한 이유를 설명한다.
- 수식이 앞뒤 논리와 어떻게 연결되는지 설명한다.
- 수식을 단순히 다시 쓰는 것으로 끝내지 않는다.
```

---

## 11.6 Argument Map Agent

목적:

```text
논문의 주장이 어떤 논리 구조로 전개되는지 보여준다.
```

출력:

```markdown
# Argument Map

## Main Claim

## Supporting Claims

### Claim 1
- Evidence:
- Where in paper:
- Strength:
- Weakness:

### Claim 2
- Evidence:
- Where in paper:
- Strength:
- Weakness:

## Assumptions

## Logical Flow

```text
Problem
  → limitation of existing approaches
  → proposed idea
  → method
  → evidence
  → conclusion
```
```

Argument Map은 깊은 이해에 매우 중요하다.

논문의 문장들을 그대로 요약하는 것이 아니라, 저자가 독자를 설득하는 구조를 드러내야 한다.

---

## 11.7 Skeptic Agent

목적:

```text
논문을 비판적으로 읽도록 돕는다.
```

출력:

```markdown
# Skeptical Review

## Strong claims

## Evidence quality

## Hidden assumptions

## Missing comparisons

## Ambiguous definitions

## Reproducibility concerns

## Questions to ask the authors
```

주의:

```text
- 비판을 위한 비판을 하지 않는다.
- 각 비판은 논문의 특정 주장, 실험, 정의, 수식과 연결되어야 한다.
- 근거 없는 추측은 별도로 표시한다.
```

---

## 11.8 Question Agent

목적:

```text
읽으면서 생길 법한 질문과 깊은 이해를 위한 질문을 생성한다.
```

질문 유형:

```text
- Clarification question
- Conceptual question
- Mathematical question
- Methodological question
- Critical question
- Connection question
- Follow-up research question
```

출력:

```markdown
# Questions

## Clarification Questions

## Conceptual Questions

## Mathematical Questions

## Methodological Questions

## Critical Questions

## Connection Questions

## Follow-up Questions
```

---

## 11.9 Self-Test Agent

목적:

```text
사용자가 논문을 제대로 이해했는지 확인한다.
```

출력:

```markdown
# Self-Test

## Level 1: Basic Understanding

1. What problem does this paper address?
2. What is the main contribution?

## Level 2: Method Understanding

1. Explain the core method in your own words.
2. Why is this assumption necessary?

## Level 3: Deep Understanding

1. What would break if assumption X did not hold?
2. How would the conclusion change if baseline Y were included?

## Level 4: Critical Understanding

1. Which claim is least supported?
2. What experiment would you add?
```

---

## 11.10 Follow-up Agent

목적:

```text
다음에 읽을 자료와 추가 학습 경로를 제안한다.
```

출력:

```markdown
# Follow-up Reading Plan

## Prerequisites to review

## Related papers

## Concepts to study

## Open questions

## Suggested reading order
```

---

# 12. Markdown Vault 출력 구조

논문 하나당 하나의 폴더를 만든다.

```text
vault/papers/{paper_slug}/
  index.md
  summary.md
  reading_guide.md
  section_notes.md
  concepts.md
  equations.md
  argument_map.md
  skeptical_review.md
  questions.md
  self_test.md
  follow_up.md
```

## 12.1 index.md

```markdown
# {Paper Title}

## Metadata

- Authors:
- Year:
- Source:
- Imported:
- Status:
- Tags:

## Reading Status

- [ ] First pass
- [ ] Section notes reviewed
- [ ] Equations reviewed
- [ ] Questions answered
- [ ] Self-test completed

## Main Files

- [[summary]]
- [[reading_guide]]
- [[section_notes]]
- [[concepts]]
- [[equations]]
- [[argument_map]]
- [[skeptical_review]]
- [[questions]]
- [[self_test]]
- [[follow_up]]

## My Notes

## Open Questions

## Final Understanding
```

---

# 13. 출력 템플릿

## 13.1 summary.md

```markdown
# Summary: {Paper Title}

## TL;DR

## Problem

## Main Contribution

## Key Idea

## Method Overview

## Evidence

## Limitations

## One-sentence reconstruction

## What I should remember
```

## 13.2 reading_guide.md

```markdown
# Reading Guide: {Paper Title}

## Before Reading

### Required background

### Important terms

### Questions to keep in mind

## Recommended Reading Strategy

## Section-by-section Goals

## After Reading Checklist
```

## 13.3 section_notes.md

```markdown
# Section Notes: {Paper Title}

## Section 1: {Title}

### Role in the paper

### Main content

### Why this section matters

### Key claims

### Important definitions

### Questions

---
```

## 13.4 equations.md

```markdown
# Equation Notes: {Paper Title}

## Equation {number}

### Original

### Variables

### Intuition

### Derivation or motivation

### How it is used

### Common misunderstanding

### My explanation
```

## 13.5 argument_map.md

```markdown
# Argument Map: {Paper Title}

## Main Claim

## Supporting Claims

## Evidence

## Assumptions

## Logical Flow

## Weak Links

## Alternative Interpretation
```

---

# 14. CLI 설계

## 14.1 기본 명령

```bash
research-butler ingest ./inbox/papers/example.pdf

research-butler analyze --doc-id <doc_id>

research-butler open --doc-id <doc_id>

research-butler query "이 논문의 핵심 가정은 뭐야?"

research-butler questions --doc-id <doc_id>

research-butler self-test --doc-id <doc_id>
```

## 14.2 읽기 상태 관리

```bash
research-butler status --doc-id <doc_id>

research-butler mark --doc-id <doc_id> --first-pass done

research-butler add-question --doc-id <doc_id> "Equation 3의 직관이 아직 애매함"

research-butler answer-question --question-id <id>
```

---

# 15. Query/RAG 기능

## 15.1 질의 예시

```text
이 논문에서 가장 중요한 정의는 뭐야?

Section 4가 전체 논리에서 어떤 역할을 해?

이 논문의 main claim과 evidence를 분리해줘.

내가 이해해야 할 수식만 골라줘.

이 논문과 비슷한 아이디어를 가진 다른 논문 찾아줘.

내 vault에서 diffusion model의 score matching 설명이 나온 논문 찾아줘.

이 논문의 약한 근거를 정리해줘.
```

## 15.2 검색 결과의 근거 표시

응답에는 가능하면 다음 정보를 포함한다.

```text
- document title
- section
- page
- chunk id
- confidence
```

---

# 16. 깊은 이해를 위한 평가 기준

## 16.1 Understanding Score

논문별로 이해도를 추적할 수 있다.

```python
@dataclass
class UnderstandingScore:
    big_picture: float
    problem_setting: float
    method_understanding: float
    equation_understanding: float
    evidence_understanding: float
    critical_understanding: float
    connection_to_prior_work: float
```

## 16.2 Artifact Quality Score

각 agent output은 생성 직후 `quality_score`를 가진다.

```text
- quality_score >= 0.70: publish
- 0.50 <= quality_score < 0.70: publish with low_confidence=true
- quality_score < 0.50: suppress artifact, mark artifact status as suppressed_low_quality
```

Generated artifact는 특히 다음 자동 점검을 통과해야 한다.

```text
- groundedness_score >= 0.80
- required_section_coverage >= 0.90
- malformed_response == false
- hallucinated_claim_count == 0 for paper-claim statements
```

이 기준을 만족하지 못하면 artifact를 low_confidence 또는 suppressed로 표시한다.
추가 cloud provider나 local model fallback은 필수가 아니다. Claude Code CLI 출력이 기준을 넘지 못해도
시스템은 source-grounded diagnostic mode로 계속 동작하며, 낮은 품질 artifact를 명시적으로 표시하거나 억제한다.
quality_score < 0.50인 artifact가 억제되면 fallback으로 source extracts, section outline,
unanswered questions만 포함한 diagnostic artifact를 생성한다.
따라서 생성 품질이 낮아도 ingest, parsing, chunking, search, source-grounded note scaffold는 계속 기능한다.

MVP quality score는 외부 정답 oracle 없이 다음 deterministic evaluator로 계산한다.
MVP v0.1에서는 artifact를 생성한 LLM이 자기 출력을 직접 채점하지 않는다.
quality evaluation은 rule-based checks, local retrieval, source citation coverage로만 수행한다.

```text
- groundedness_score: artifact의 paper-claim 문장이 source chunk/page reference를 갖는 비율
- required_section_coverage: artifact template의 required fields 중 non-empty이고 source-linked인 필드 비율
- hallucinated_claim_count: source retrieval top-k 안에서 lexical/semantic support가 없는 paper-claim 수
- malformed_response: required markdown headings 또는 JSON/schema fields 누락 여부
```

semantic support는 local embedding 검색과 exact citation/page reference를 함께 사용한다.
판단이 애매하면 claim을 unsupported로 세어 점수를 보수적으로 낮춘다.

Hallucinated claim 판정 알고리즘:

```text
1. artifact에서 paper-claim 문장을 rule-based로 추출한다.
   - citation marker, page/chunk reference, "the paper claims/shows/proposes" 패턴을 우선 사용한다.
2. 각 claim에 대해 cited chunk가 있으면 cited chunk를 먼저 검사한다.
3. cited chunk가 없거나 support가 약하면 local vector search top_k=5를 수행한다.
4. support 조건:
   - exact citation/page reference가 있고 referenced text에 claim 핵심 명사가 포함되면 supported
   - 또는 embedding cosine similarity >= 0.78이고 lexical keyword overlap >= 0.30이면 supported
5. 위 조건을 만족하지 못하면 unsupported로 표시한다.
6. unsupported paper-claim 수가 hallucinated_claim_count이다.
```

이 evaluator는 보수적으로 설계되어 false positive unsupported를 허용한다.
unsupported claim은 자동으로 사실로 삭제하지 않고, low_confidence/suppressed 판정에만 사용한다.

## 16.3 체크리스트

```markdown
# Understanding Checklist

## Big Picture
- [ ] 이 논문이 해결하려는 문제를 설명할 수 있다.
- [ ] 기존 방법의 한계를 설명할 수 있다.
- [ ] 저자의 핵심 아이디어를 한 문장으로 말할 수 있다.

## Method
- [ ] 방법의 입력과 출력을 설명할 수 있다.
- [ ] 알고리즘의 각 단계가 왜 필요한지 설명할 수 있다.
- [ ] 핵심 수식의 변수와 의미를 설명할 수 있다.

## Evidence
- [ ] 어떤 실험 또는 증명이 주장을 뒷받침하는지 설명할 수 있다.
- [ ] 가장 중요한 baseline이 무엇인지 설명할 수 있다.
- [ ] 결과 표/그림의 핵심 메시지를 설명할 수 있다.

## Critical Reading
- [ ] 논문의 약한 가정을 하나 이상 말할 수 있다.
- [ ] 추가로 보고 싶은 실험 또는 증명을 제안할 수 있다.
- [ ] 관련 논문과 차이를 설명할 수 있다.
```

---

# 17. MVP 범위

## 17.1 MVP v0.1

처음 버전은 PDF 논문 하나를 깊게 읽는 것에 집중한다.

지원 범위:

```text
Input:
- PDF file

Processing:
- PDF text extraction
- section detection
- chunking
- embedding
- summary generation
- reading guide generation
- section notes generation
- question generation
- self-test generation

Output:
- Markdown vault
```

MVP 입력 제약:

```text
- OCR은 MVP 범위에서 제외한다.
- PDF가 scanned image 중심이고 extractable text가 없으면 unsupported로 표시하고 처리하지 않는다.
- OCR 연동(Tesseract, surya 등)은 v0.2 이후 후보 기능으로 둔다.
- MVP의 주 입력 언어는 English paper이다.
- 출력 언어는 Korean 또는 English를 설정할 수 있다.
- Korean paper는 extractable text가 있으면 best-effort로 처리한다.
- 그 외 non-English paper는 MVP에서 unsupported 또는 best-effort로 표시한다.
```

데이터 보존 정책:

```text
- 원본 PDF는 data/raw/에 영구 보존한다.
- 추출 텍스트는 data/parsed/에 저장한다.
- chunk 결과는 data/chunks/에 저장한다.
- content_hash로 동일 PDF 중복 ingest를 막는다.
- 같은 source_path의 PDF라도 content_hash가 바뀌면 새 document version으로 ingest한다.
- 본문 텍스트가 같고 PDF annotation만 바뀐 경우에는 새 document version을 만들지 않고 annotation overlay로 저장한다.
- annotation overlay는 document_id, annotation_hash, source_path, imported_at을 기록한다.
- 본문 텍스트 자체가 바뀐 경우에만 새 document version으로 ingest한다.
- PDF 내부 annotation은 raw PDF와 별도로 data/annotations/에 보존하며, parser가 추출할 수 있으면 notes 후보로 표시한다.
- 새 version은 previous_document_id를 통해 이전 version과 연결한다.
- 기존 artifacts와 notes는 덮어쓰지 않고 이전 version에 남긴다.
- 사용자가 새 version을 canonical로 지정하면 index.md의 current pointer만 새 version으로 이동한다.
- document_concepts links는 document version별로 유지한다.
- 새 version이 canonical이 되면 기본 concept search는 canonical/current version의 links를 우선 사용한다.
- superseded version의 concept links는 보존하지만 기본 검색에서는 숨기고, `--include-superseded`가 있을 때만 포함한다.
- superseded document version의 vector embeddings는 rollback을 위해 보존하지만 기본 query에서는 사용하지 않는다.
- 기본 query는 canonical/current document version의 active index_version만 사용한다.
- superseded embeddings는 `--include-superseded`가 있을 때만 검색 대상에 포함한다.
- 사용자가 원본 PDF 삭제를 원할 경우 별도 cleanup 명령으로 명시적으로 삭제한다.
- 문서를 삭제하면 원본 PDF, parsed text, chunks, vector entries, generated artifacts,
  vault files를 모두 cascade delete한다.
- 기본 삭제는 7일 soft-delete grace period를 거친다.
- grace period 동안 데이터는 data/trash/{doc_id}/로 이동하고 vector entries는 inactive로 표시한다.
- cascade delete는 soft-delete 시점에 logical cascade로 적용된다.
- 즉, 관련 raw PDF, parsed text, chunks, generated artifacts, vault files는 trash로 이동하고,
  metadata와 vector entries는 inactive/deleted_pending_purge 상태가 된다.
- permanent purge 시점에는 trash 파일과 inactive metadata/vector entries를 물리 삭제한다.
- inactive vector entries는 query time에 항상 필터링되며 검색 결과에 나타나면 안 된다.
- soft-delete/trash 상태의 문서 chunks와 concepts는 cross-document search 결과에 나타나면 안 된다.
- `research-butler cleanup --trash`가 영구 삭제를 수행할 때 inactive vector entries도 물리 삭제한다.
- trash는 7일이 지난 뒤 `research-butler cleanup --trash` 실행 시 영구 삭제한다.
- 자동 purge는 MVP에서 수행하지 않는다.
- 즉시 영구 삭제는 `research-butler delete --doc-id <doc_id> --force`에서만 허용한다.
- `--force`는 grace period만 우회한다.
- `--force`도 destructive command이므로 timestamped backup, explicit confirmation, PRAGMA integrity_check를 반드시 수행한다.
- 분석 결과를 보존하려면 삭제 전에 export 명령으로 별도 위치에 내보낸다.
- export 기본값은 raw PDF, parsed text, chunks, metadata JSON, generated artifacts, vault Markdown files를 하나의 bundle로 내보내는 것이다.
- Markdown만 내보내려면 `research-butler export --doc-id <doc_id> --markdown-only`를 사용한다.
- concept가 여러 문서에서 참조되는 경우, 문서 삭제는 document_concepts link만 삭제한다.
- cross-document concept reference는 문서 삭제를 block하지 않는다.
- 다만 삭제 대상 문서가 다른 문서와 concept를 공유하면 CLI는 explicit confirmation을 요구한다.
- confirmation 후에는 document_concepts link만 제거하고 공유 concept 자체는 유지한다.
- concept는 더 이상 참조하는 문서가 없고 사용자가 manual pin을 남기지 않은 경우에만 삭제한다.
```

이 정책을 기본값으로 두는 이유는 PDF parser, section detector, prompt가 개선되었을 때
기존 논문을 다시 처리할 수 있어야 하기 때문이다.

LLM 비용 및 rate limit 정책:

```text
Default:
- MVP v0.1은 Claude Code CLI 호출을 사용하며, 별도의 in-app provider billing budget을 집행하지 않는다.

When cloud provider is enabled:
- 이 항목은 v0.2 direct provider integration에만 적용된다.
- --dry-run으로 예상 token usage와 예상 비용을 먼저 출력한다.
- settings.yaml의 max_tokens_per_document로 논문 1편당 최대 토큰 사용량을 제한한다.
- rate_limit_per_minute로 provider 호출 속도를 제한한다.
- 제한을 넘으면 workflow를 중단하지 않고 해당 agent를 skipped로 표시한다.
- 기본 max_tokens_per_document는 200,000 tokens이다.
- max_tokens_per_document는 cloud provider가 소비하는 generation, embedding, quality evaluation token을 모두 포함한다.
- MVP v0.1의 rule-based quality evaluation은 cloud billing budget에 포함하지 않는다.
- agent별 token share는 settings.yaml에서 설정하며, 기본값은 summary 20%, reading_guide 15%,
  section_notes 30%, questions 15%, self_test 20%이다.
- 개별 agent가 할당량을 넘으면 해당 agent를 skipped로 표시하고 document status를 partial로 둔다.
```

Vector index versioning 정책:

```text
- embedding model, embedding dimension, chunking strategy, chunk size, overlap을 index_version metadata로 저장한다.
- chunking strategy 또는 embedding model이 바뀌면 기존 embedding을 덮어쓰지 않고 새 index_version을 만든다.
- 검색은 active index_version만 사용한다.
- `research-butler reindex --doc-id <doc_id> --activate`가 성공하면 active index_version을 새 버전으로 전환한다.
- 이전 index_version은 rollback을 위해 보존하며, `research-butler vector gc`로 명시적으로 삭제한다.
```

Chunking 기본 전략:

```text
- chunking algorithm: section-aware sentence-boundary chunking
- target chunk size: 800 tokens
- hard max chunk size: 1,000 tokens
- overlap: 120 tokens
- section boundary는 넘지 않는다.
- 하나의 문장이 hard max를 넘으면 문장 내부를 1,000 token 이하로 split한다.
- tables, equations, figure captions는 metadata_json에 block_type을 기록하고 가능한 한 같은 chunk에 보존한다.
- chunk_id는 document_id + section_id + chunk_index + chunking_strategy_version으로 결정한다.
```

API server 노출 정책:

```text
- FastAPI server는 MVP v0.1 범위가 아니며 v0.2 이후 후보이다.
- v0.2 이후 FastAPI server를 추가하더라도 기본적으로 127.0.0.1에만 bind한다.
- network-accessible bind address(0.0.0.0 또는 LAN IP)는 MVP에서 지원하지 않는다.
- 향후 network-accessible API를 열 경우 bearer token 인증과 CORS allowlist가 필수이다.
- authentication/authorization이 없는 API는 localhost-only 개발 인터페이스로만 허용한다.
```

Prompt versioning 정책:

```text
- 모든 artifact에는 model_name과 prompt_version을 저장한다.
- prompt가 업데이트되어도 기존 artifact를 자동 재생성하지 않는다.
- 사용자가 명시적으로 `research-butler regenerate --doc-id <doc_id> --artifact <type>`을 실행한 경우에만 재생성한다.
- 재생성된 artifact는 새 prompt_version으로 저장하고, 기존 artifact는 superseded 상태로 보존한다.
- superseded artifact는 artifact별 최근 5개 버전 또는 180일 중 더 먼저 도달한 한도를 적용한다.
- `research-butler cleanup --superseded-artifacts`는 한도를 넘은 superseded artifact를 삭제한다.
- 동일 논문을 prompt/model upgrade 이후 다시 ingest하는 경우, 사용자가 vault에 남긴 수동 notes와 annotations는 절대 덮어쓰지 않는다.
- 자동 생성 영역은 managed block으로 분리하고, 재생성 시 managed block만 교체한다.
```

Managed block 정의:

```markdown
<!-- rb:managed:start artifact=summary prompt_version=v1 -->
generated content
<!-- rb:managed:end -->
```

```text
- marker 밖의 내용은 user content로 간주하고 regenerate가 수정하지 않는다.
- 사용자가 managed block 내부를 직접 수정한 경우, regenerate 전에 기존 파일을 vault/.history/에 복사한 뒤 managed block을 교체한다.
- marker가 손상되어 경계를 판단할 수 없으면 regenerate를 중단하고 conflict file을 생성한다.
- template version 변경으로 marker 밖 user content와 새 파일 구조가 충돌하면 기존 파일은 그대로 두고
  `{artifact}.new.md`를 생성한 뒤 수동 merge를 요구한다.
- vault/.history/는 artifact별 최근 20개 버전 또는 90일 중 더 먼저 도달한 한도를 적용한다.
- `research-butler cleanup --history`는 한도를 넘은 history backup을 삭제한다.
```

생성 파일:

```text
summary.md
reading_guide.md
section_notes.md
questions.md
self_test.md
```

## 17.2 MVP에서 제외할 것

```text
- GitHub repository 분석
- 자동 web crawling
- related paper 자동 검색
- citation graph
- advanced UI
- FastAPI server
- cloud LLM / cloud embedding provider
- cloud consent audit architecture
- cross-document concept linking
- multi-user support
- 자동 실험 코드 생성
```

---

# 18. v0.2 확장

v0.2에서는 더 깊은 이해를 위한 산출물을 추가한다.

```text
- equation notes
- concept map
- argument map
- skeptical review
- follow-up reading plan
```

---

# 19. v0.3 확장

v0.3에서는 개인 지식베이스 기능을 강화한다.

```text
- 논문 간 연결
- concept별 index
- related work map
- reading history
- spaced repetition question
- weekly research review
```

---

# 20. Python Workflow Pseudo-code

```python
def run_deep_reading_workflow(pdf_path: Path) -> Document | None:
    doc = ingest_pdf(pdf_path)

    if is_duplicate(doc.content_hash):
        return

    raw_text = extract_pdf_text(pdf_path)
    sections = detect_sections(raw_text)
    chunks = chunk_sections(sections)

    save_document(doc)
    save_sections(sections)
    save_chunks(chunks)
    index_chunks(chunks)

    summary = summary_agent.run(doc, sections, chunks)
    reading_guide = reading_guide_agent.run(doc, sections, chunks)
    section_notes = section_explainer_agent.run(doc, sections)
    questions = question_agent.run(doc, sections, chunks)
    self_test = self_test_agent.run(doc, sections, chunks)

    write_paper_vault(
        doc=doc,
        summary=summary,
        reading_guide=reading_guide,
        section_notes=section_notes,
        questions=questions,
        self_test=self_test,
    )

    mark_document_status(doc.id, "written")
    return doc


def run_full_deep_reading_workflow(pdf_path: Path) -> None:
    doc = run_deep_reading_workflow(pdf_path)
    if doc is None:
        return

    sections = load_sections(doc.id)
    chunks = load_chunks(doc.id)

    concepts = concept_agent.run(doc, sections, chunks)
    equations = equation_explainer_agent.run(doc, sections, chunks)
    argument_map = argument_agent.run(doc, sections, chunks)
    skeptical_review = skeptic_agent.run(doc, sections, chunks)
    follow_up = followup_agent.run(doc, sections, chunks)

    write_deep_artifacts(
        doc=doc,
        concepts=concepts,
        equations=equations,
        argument_map=argument_map,
        skeptical_review=skeptical_review,
        follow_up=follow_up,
    )

    mark_document_status(doc.id, "written")
```

---

# 21. Prompt 설계

## 21.1 공통 Grounding Rule

모든 agent는 다음 규칙을 따른다.

```markdown
You must distinguish between:
1. What is explicitly stated in the paper.
2. What is inferred from the paper.
3. What is background knowledge.
4. What is uncertain or requires verification.

Do not invent claims, definitions, results, or equations.
If the provided text is insufficient, say so clearly.
```

## 21.2 Reading Guide Agent Prompt

```markdown
You are a research reading guide.

Your task is not to summarize the paper only.
Your task is to help the reader deeply understand the paper.

Produce:
- required background
- key terms
- section-by-section reading goals
- questions to keep in mind
- what to understand after reading

Separate explicit paper content from your own reading advice.
```

## 21.3 Section Explainer Agent Prompt

```markdown
You are a section-level paper explainer.

For each section, explain:
- what role this section plays in the whole paper
- what the section claims
- what concepts are introduced
- how it connects to previous and next sections
- what the reader should focus on
- what questions remain

Do not merely summarize sentences.
Explain the function of the section in the paper's argument.
```

## 21.4 Equation Explainer Agent Prompt

```markdown
You are a mathematical explanation agent.

For each important equation, explain:
- what each variable means
- why the equation appears
- what intuition it captures
- how it connects to the method or proof
- what would be misunderstood easily
- what background knowledge is needed

If the equation is not fully recoverable from the parsed text, say so.
```

## 21.5 Argument Map Agent Prompt

```markdown
You are an argument reconstruction agent.

Reconstruct the paper's reasoning structure:
- main claim
- supporting claims
- evidence
- assumptions
- logical dependencies
- weak links
- alternative interpretations

Avoid generic criticism.
Tie every claim to the paper's text where possible.
```

## 21.6 Self-Test Agent Prompt

```markdown
You are a research comprehension examiner.

Generate questions that test whether the reader truly understands the paper.

Include:
- basic comprehension questions
- method questions
- equation questions
- critical reasoning questions
- connection questions

The questions should help the reader discover gaps in understanding.
```

---

# 22. Quality Checklist

각 논문 분석 결과에 대해 다음을 자동 점검한다.

```text
- summary가 너무 얕지 않은가?
- reading guide가 실제 독서 전략을 제공하는가?
- section notes가 section의 역할을 설명하는가?
- concepts가 정의, 직관, 논문 내 역할을 모두 포함하는가?
- equations가 변수, 의미, 사용 위치를 설명하는가?
- argument map이 claim/evidence/assumption을 분리하는가?
- skeptic review가 구체적 근거를 갖는가?
- self-test가 단순 암기 질문을 넘어서 깊은 이해를 요구하는가?
- 불확실한 부분을 명시했는가?
```

---

# 23. 구현 우선순위

## Phase 1: PDF deep reading MVP

```text
1. PDF loading
2. text extraction
3. section detection
4. chunking
5. metadata DB
6. vector index
7. summary.md 생성
8. reading_guide.md 생성
9. section_notes.md 생성
10. questions.md 생성
11. self_test.md 생성
```

## Phase 2: Deep understanding artifacts

```text
1. concepts.md
2. equations.md
3. argument_map.md
4. skeptical_review.md
5. self_test.md
6. follow_up.md
```

## Phase 3: Knowledge base

```text
1. concept index
2. cross-paper search
3. related paper map
4. personal question tracker
5. reading history
6. weekly review
```

---

# 24. 최종 설계 요약

Local Research Butler의 핵심은 다음이다.

```text
논문을 저장하는 시스템이 아니다.
논문을 요약하는 시스템도 아니다.

논문을 깊게 읽고,
논문이 세우는 문제,
논문의 주장 구조,
수식과 개념의 의미,
근거의 강약,
내가 모르는 지점을
체계적으로 드러내는 시스템이다.
```

따라서 MVP의 핵심 산출물은 다음이어야 한다.

```text
summary.md
reading_guide.md
section_notes.md
questions.md
self_test.md
```

그리고 이후 깊은 이해를 위해 다음을 추가한다.

```text
concepts.md
equations.md
argument_map.md
skeptical_review.md
follow_up.md
```

가장 중요한 설계 원칙은 이것이다.

> The system should not pretend to understand the paper for the user.  
> It should help the user understand the paper more deeply.
