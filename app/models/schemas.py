# -*- coding: utf-8 -*-
"""FastAPI 요청과 응답 데이터의 Pydantic 스키마입니다."""

# 요청 필드 검증을 위해 BaseModel과 Field를 가져옵니다.
from pydantic import BaseModel, Field
# 허용된 공급자 문자열을 제한하기 위해 Literal을 가져옵니다.
from typing import Literal


class ChatRequest(BaseModel):
    """통합 비즈니스 에이전트 채팅 요청입니다."""
    message: str = Field(min_length=1, description="분석하거나 실행할 사용자 질문")
    provider: Literal["openai", "gemini"] = Field(default="openai", description="사용할 LLM 공급자")
    thread_id: str = Field(default="business-session", min_length=1, description="멀티턴 대화 구분 값")


class ToolCallRequest(BaseModel):
    """MCP 호환 도구 직접 호출 요청입니다."""
    tool_name: Literal["monthly_sales", "csv_preview", "data_summary", "data_files"]
    month: str = ""
    filename: str = "monthly_sales.csv"
    limit: int = Field(default=10, ge=1, le=100)


class A2AMessageRequest(BaseModel):
    """A2A 전문 에이전트 직접 위임 요청입니다."""
    agent_name: str = Field(min_length=1)
    message: str = Field(min_length=1)
    provider: Literal["openai", "gemini"] = "openai"


class PromptLabRequest(BaseModel):
    """프롬프트 엔지니어링 실습 요청입니다.

    같은 질문에 대해 System Prompt·Temperature·Top_p·Few-shot 설정을 바꿔 가며
    결과가 어떻게 달라지는지 비교하기 위한 스키마입니다.
    """
    # 실습에서 비교할 실제 질문입니다.
    message: str = Field(min_length=1, description="프롬프트에 따라 결과를 비교할 질문")
    # 사용할 LLM 공급자입니다.
    provider: Literal["openai", "gemini"] = Field(default="openai", description="사용할 LLM 공급자")
    # 선택한 프리셋 식별자입니다(basic/expert/friendly/step_by_step/json).
    prompt_type: str = Field(default="basic", description="선택한 프롬프트 프리셋 값")
    # 화면에서 수정 가능한 System Prompt 본문입니다.
    system_prompt: str = Field(default="", description="모델의 역할·규칙을 정의하는 시스템 프롬프트")
    # 질문 앞에 붙는 수행 지시문입니다.
    instruction: str = Field(default="", description="질문에 함께 적용할 수행 지시문")
    # 샘플링 다양성을 조절하는 temperature 값입니다.
    temperature: float = Field(default=0.7, ge=0.0, le=1.0, description="0에 가까울수록 일관, 클수록 다양")
    # 누적 확률 상위 토큰만 선택하는 top_p 값입니다.
    top_p: float = Field(default=1.0, ge=0.0, le=1.0, description="1.0이면 제한 없음, 낮출수록 보수적")
    # Few-shot 예시 원문입니다(Q:/A: 형식 권장, 비워도 됩니다).
    few_shot: str = Field(default="", description="Few-shot 예시. 'Q: ...' / 'A: ...' 줄로 작성")
