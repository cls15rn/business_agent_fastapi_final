# -*- coding: utf-8 -*-
"""프롬프트 엔지니어링 실습 서비스입니다.

같은 질문이라도 다음 요소에 따라 결과가 어떻게 달라지는지 비교합니다.
  - System Prompt(프리셋): 기본 / 전문가 / 친절한 설명 / 단계별 사고 / JSON 출력
  - Temperature: 답변의 일관성과 다양성
  - Top_p: 누적 확률 기반 토큰 후보 제한
  - Few-shot: 예시 제공을 통한 형식·톤 유도
"""

# 실습 답변을 안전하게 문자열로 변환하기 위한 유틸리티를 가져옵니다.
from app.services.message_utils import extract_text
# temperature·top_p 를 반영한 채팅 모델을 생성하는 공통 함수를 가져옵니다.
from app.core.common import get_chat


# 프론트엔드 select 태그와 1:1로 대응하는 프롬프트 프리셋 목록입니다.
# 각 항목은 value(식별자), label(표시명), system_prompt, instruction 으로 구성됩니다.
PROMPT_PRESETS: list[dict[str, str]] = [
    {
        "value": "basic",
        "label": "기본 Prompt",
        "system_prompt": "너는 사용자의 질문에 정확하고 간결하게 답하는 도우미다.",
        "instruction": "아래 질문에 답해 줘.",
    },
    {
        "value": "expert",
        "label": "전문가 Prompt",
        "system_prompt": (
            "너는 해당 분야 15년 경력의 전문가다. 근거와 핵심 개념을 정확한 용어로 설명하고, "
            "일반화·추측을 피하며 실무적으로 유용한 관점을 제시한다."
        ),
        "instruction": "전문가의 관점에서 근거와 함께 깊이 있게 설명해 줘.",
    },
    {
        "value": "friendly",
        "label": "친절한 설명 Prompt",
        "system_prompt": (
            "너는 처음 배우는 사람도 이해할 수 있게 설명하는 친절한 선생님이다. "
            "쉬운 비유와 일상적인 예시를 사용하고 어려운 용어는 바로 풀어서 설명한다."
        ),
        "instruction": "초보자도 이해할 수 있도록 쉬운 예시를 들어 친절하게 설명해 줘.",
    },
    {
        "value": "step_by_step",
        "label": "단계별 사고 Prompt",
        "system_prompt": (
            "너는 문제를 단계적으로 사고(Chain of Thought)하는 분석가다. "
            "결론에 이르는 과정을 번호가 매겨진 단계로 나누어 논리적으로 전개한 뒤 최종 답을 제시한다."
        ),
        "instruction": "먼저 생각의 과정을 단계별로 나누어 설명하고, 마지막에 결론을 정리해 줘.",
    },
    {
        "value": "json",
        "label": "JSON 출력 Prompt",
        "system_prompt": (
            "너는 결과를 오직 유효한 JSON 형식으로만 출력하는 API다. "
            "설명·인사말·마크다운 코드펜스 없이 JSON 객체 하나만 반환한다."
        ),
        "instruction": (
            "다음 스키마의 JSON으로만 답해 줘: "
            '{"summary": "한 줄 요약", "key_points": ["핵심1", "핵심2"], "answer": "상세 답변"}'
        ),
    },
]

# value 로 프리셋을 빠르게 찾기 위한 조회용 딕셔너리입니다.
_PRESET_INDEX: dict[str, dict[str, str]] = {item["value"]: item for item in PROMPT_PRESETS}


def list_presets() -> list[dict[str, str]]:
    """프론트엔드가 사용할 프롬프트 프리셋 목록을 반환합니다."""
    # 정의된 프리셋 목록을 그대로 반환합니다.
    return PROMPT_PRESETS


def _parse_few_shot(raw: str) -> list[tuple[str, str]]:
    """Few-shot 원문을 (질문, 답변) 예시 쌍 목록으로 변환합니다.

    'Q:' 로 시작하는 줄을 입력, 'A:' 로 시작하는 줄을 기대 출력으로 해석합니다.
    형식이 맞지 않으면 빈 목록을 반환해 호출 측에서 대체 처리하도록 합니다.
    """
    # 완성된 예시 쌍을 담을 목록을 준비합니다.
    pairs: list[tuple[str, str]] = []
    # 현재 수집 중인 질문과 답변을 임시로 보관합니다.
    current_q: str | None = None
    current_a: str | None = None
    # 입력을 줄 단위로 순회합니다.
    for line in raw.splitlines():
        # 각 줄의 앞뒤 공백을 제거합니다.
        stripped = line.strip()
        # 빈 줄은 건너뜁니다.
        if not stripped:
            continue
        # 'Q:' 로 시작하면 새로운 질문의 시작으로 봅니다.
        if stripped[:2].upper() == "Q:":
            # 직전에 질문과 답변이 모두 준비되어 있으면 하나의 예시로 확정합니다.
            if current_q is not None and current_a is not None:
                pairs.append((current_q, current_a))
                current_a = None
            # 새 질문 본문을 저장합니다.
            current_q = stripped[2:].strip()
        # 'A:' 로 시작하면 현재 질문에 대한 답변으로 봅니다.
        elif stripped[:2].upper() == "A:":
            current_a = stripped[2:].strip()
    # 마지막으로 수집된 질문·답변 쌍이 남아 있으면 추가합니다.
    if current_q is not None and current_a is not None:
        pairs.append((current_q, current_a))
    # 완성된 예시 쌍 목록을 반환합니다.
    return pairs


def run_prompt_lab(request) -> dict[str, object]:
    """실습 설정(System Prompt·Temperature·Top_p·Few-shot)을 적용해 답변을 생성합니다."""
    # LangChain 표준 메시지 타입을 지연 import 합니다.
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    # 선택된 프리셋을 조회합니다(없으면 기본 프리셋을 사용합니다).
    preset = _PRESET_INDEX.get(request.prompt_type, _PRESET_INDEX["basic"])
    # 화면에서 수정된 System Prompt 를 우선 사용하고, 비어 있으면 프리셋 값을 사용합니다.
    system_prompt = request.system_prompt.strip() or preset["system_prompt"]
    # 화면에서 수정된 지시문을 우선 사용하고, 비어 있으면 프리셋 지시문을 사용합니다.
    instruction = request.instruction.strip() or preset["instruction"]

    # temperature·top_p 를 반영한 채팅 모델을 생성합니다.
    model = get_chat(provider=request.provider, temperature=request.temperature, top_p=request.top_p)

    # LLM 에 전달할 메시지 목록을 시스템 프롬프트로 시작합니다.
    messages: list[object] = [SystemMessage(content=system_prompt)]

    # Few-shot 원문을 예시 쌍으로 파싱합니다.
    shots = _parse_few_shot(request.few_shot)
    # 파싱에 성공하면 (사용자→모델) 예시 대화를 그대로 주입합니다.
    if shots:
        for example_q, example_a in shots:
            messages.append(HumanMessage(content=example_q))
            messages.append(AIMessage(content=example_a))
    # 형식은 맞지 않지만 내용이 있으면 시스템 프롬프트에 참고 예시로 덧붙입니다.
    elif request.few_shot.strip():
        messages[0] = SystemMessage(content=f"{system_prompt}\n\n[참고 예시]\n{request.few_shot.strip()}")

    # 지시문과 실제 질문을 결합해 마지막 사용자 메시지를 구성합니다.
    final_user = f"{instruction}\n\n[질문]\n{request.message.strip()}" if instruction else request.message.strip()
    messages.append(HumanMessage(content=final_user))

    # 구성한 메시지로 모델을 호출합니다.
    response = model.invoke(messages)
    # 응답에서 사람이 읽을 수 있는 텍스트를 추출합니다.
    answer = extract_text(response)

    # 답변과 함께 어떤 설정으로 생성했는지 반환해 비교 실습을 돕습니다.
    return {
        "answer": answer,
        "prompt_type": preset["value"],
        "provider": request.provider,
        "temperature": request.temperature,
        "top_p": request.top_p,
        "few_shot_count": len(shots),
        "system_prompt": system_prompt,
        "instruction": instruction,
    }
