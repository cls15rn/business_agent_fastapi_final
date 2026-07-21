// 통합 에이전트 실행 버튼 요소를 가져옵니다.
const button = document.getElementById("sendButton");
// 사용자 질문 입력 요소를 가져옵니다.
const message = document.getElementById("message");
// 최종 답변을 표시할 요소를 가져옵니다.
const answer = document.getElementById("answer");
// 선택된 실행 경로를 표시할 요소를 가져옵니다.
const route = document.getElementById("route");
// LangGraph 실행 추적을 표시할 요소를 가져옵니다.
const trace = document.getElementById("trace");

// 사용자가 실행 버튼을 눌렀을 때 비동기 요청을 수행합니다.
button.addEventListener("click", async () => {
    // 입력 질문의 앞뒤 공백을 제거합니다.
    const text = message.value.trim();
    // 질문이 비어 있으면 API를 호출하지 않고 안내합니다.
    if (!text) {
        answer.textContent = "질문을 입력하세요.";
        return;
    }
    // 중복 요청을 막기 위해 버튼을 비활성화합니다.
    button.disabled = true;
    // 실행 상태를 답변 영역에 표시합니다.
    answer.textContent = "실행 중...";
    // 이전 실행 경로를 초기화합니다.
    route.textContent = "-";
    // 이전 실행 추적을 초기화합니다.
    trace.textContent = "-";
    try {
        // FastAPI 통합 채팅 엔드포인트에 JSON POST 요청을 전송합니다.
        const response = await fetch("/api/v1/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                message: text,
                provider: document.getElementById("provider").value,
                thread_id: document.getElementById("threadId").value.trim() || "business-session"
            })
        });
        // 응답 본문을 JSON 객체로 변환합니다.
        const data = await response.json();
        // HTTP 오류이면 FastAPI의 detail 메시지를 예외로 변환합니다.
        if (!response.ok) {
            throw new Error(data.detail || "요청 실패");
        }
        // 최종 답변을 화면에 표시합니다.
        answer.textContent = data.answer || "답변 없음";
        // LangGraph 분류 경로와 A2A 대상을 표시합니다.
        route.textContent = `${data.route || "-"} → ${data.target_agent || "-"}`;
        // 단계별 실행 추적을 줄바꿈 문자열로 변환해 표시합니다.
        trace.textContent = (data.trace || []).map((item) => `[${item.stage}] ${item.detail}`).join("\n") || "-";
    } catch (error) {
        // 네트워크 또는 서버 오류 메시지를 답변 영역에 표시합니다.
        answer.textContent = `오류: ${error.message}`;
    } finally {
        // 성공 또는 실패와 관계없이 다시 요청할 수 있도록 버튼을 활성화합니다.
        button.disabled = false;
    }
});

// ===== Prompt Engineering 실습 =====

// 프롬프트 유형 선택 select 요소를 가져옵니다.
const promptType = document.getElementById("promptType");
// 자동 입력 대상인 System Prompt 텍스트 영역을 가져옵니다.
const systemPrompt = document.getElementById("systemPrompt");
// 자동 입력 대상인 수행 지시문 텍스트 영역을 가져옵니다.
const customInstruction = document.getElementById("customInstruction");
// Few-shot 예시 입력 영역을 가져옵니다.
const fewShot = document.getElementById("fewShot");
// 실습용 질문 입력 영역을 가져옵니다.
const promptMessage = document.getElementById("promptMessage");
// Temperature 슬라이더와 현재 값 표시 요소를 가져옵니다.
const temperature = document.getElementById("temperature");
const tempValue = document.getElementById("tempValue");
// Top_p 슬라이더와 현재 값 표시 요소를 가져옵니다.
const topP = document.getElementById("topP");
const topPValue = document.getElementById("topPValue");
// 실습 실행 버튼과 결과·설정 표시 요소를 가져옵니다.
const promptRunButton = document.getElementById("promptRunButton");
const promptResult = document.getElementById("promptResult");
const promptConfig = document.getElementById("promptConfig");
// 실습용 LLM 공급자 선택 요소를 가져옵니다.
const labProvider = document.getElementById("labProvider");

// 프롬프트 프리셋을 JS 안에 직접 정의합니다.
// select에서 유형을 선택하면 이 값들이 즉시 자동 입력되며(서버 통신 불필요),
// 자동 입력된 내용은 직접 수정한 뒤 실행할 수 있습니다.
let promptPresets = [
    {
        value: "basic",
        system_prompt: "너는 사용자의 질문에 정확하고 간결하게 답하는 도우미다.",
        instruction: "아래 질문에 답해 줘."
    },
    {
        value: "expert",
        system_prompt: "너는 해당 분야 15년 경력의 전문가다. 근거와 핵심 개념을 정확한 용어로 설명하고, 일반화·추측을 피하며 실무적으로 유용한 관점을 제시한다.",
        instruction: "전문가의 관점에서 근거와 함께 깊이 있게 설명해 줘."
    },
    {
        value: "friendly",
        system_prompt: "너는 처음 배우는 사람도 이해할 수 있게 설명하는 친절한 선생님이다. 쉬운 비유와 일상적인 예시를 사용하고 어려운 용어는 바로 풀어서 설명한다.",
        instruction: "초보자도 이해할 수 있도록 쉬운 예시를 들어 친절하게 설명해 줘."
    },
    {
        value: "step_by_step",
        system_prompt: "너는 문제를 단계적으로 사고(Chain of Thought)하는 분석가다. 결론에 이르는 과정을 번호가 매겨진 단계로 나누어 논리적으로 전개한 뒤 최종 답을 제시한다.",
        instruction: "먼저 생각의 과정을 단계별로 나누어 설명하고, 마지막에 결론을 정리해 줘."
    },
    {
        value: "json",
        system_prompt: "너는 결과를 오직 유효한 JSON 형식으로만 출력하는 API다. 설명·인사말·마크다운 코드펜스 없이 JSON 객체 하나만 반환한다.",
        instruction: '다음 스키마의 JSON으로만 답해 줘: {"summary": "한 줄 요약", "key_points": ["핵심1", "핵심2"], "answer": "상세 답변"}'
    }
];

// 선택된 유형에 맞는 System Prompt와 지시문을 자동 입력합니다.
function applySelectedPreset() {
    // 현재 선택값과 일치하는 프리셋을 찾습니다.
    const preset = promptPresets.find(
        (item) => item.value === promptType.value
    );

    // 일치하는 프리셋이 없으면 아무것도 하지 않습니다.
    if (!preset) {
        return;
    }

    // 프리셋의 System Prompt와 지시문을 각 입력란에 채웁니다.
    systemPrompt.value = preset.system_prompt;
    customInstruction.value = preset.instruction;
}

// 유형이 바뀔 때마다 자동 입력을 다시 수행합니다.
promptType.addEventListener("change", applySelectedPreset);
// 슬라이더 값이 바뀌면 화면의 숫자 배지를 갱신합니다.
temperature.addEventListener("input", () => {
    tempValue.textContent = Number(temperature.value).toFixed(1);
});
topP.addEventListener("input", () => {
    topPValue.textContent = Number(topP.value).toFixed(2);
});

// 실행 버튼을 누르면 현재 설정으로 실습 API를 호출합니다.
promptRunButton.addEventListener("click", async () => {
    // 질문 입력값의 앞뒤 공백을 제거합니다.
    const text = promptMessage.value.trim();
    // 질문이 비어 있으면 호출하지 않고 안내합니다.
    if (!text) {
        promptResult.textContent = "질문을 입력하세요.";
        return;
    }
    // 중복 실행을 막기 위해 버튼을 비활성화합니다.
    promptRunButton.disabled = true;
    // 실행 중 상태를 표시하고 이전 설정 표시를 초기화합니다.
    promptResult.textContent = "실행 중...";
    promptConfig.textContent = "-";
    try {
        // 실습 실행 엔드포인트에 현재 설정을 JSON으로 전송합니다.
        const response = await fetch("/api/v1/prompt-lab/run", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                message: text,
                provider: labProvider.value,
                prompt_type: promptType.value,
                system_prompt: systemPrompt.value,
                instruction: customInstruction.value,
                temperature: Number(temperature.value),
                top_p: Number(topP.value),
                few_shot: fewShot.value
            })
        });
        // 응답 본문을 JSON으로 변환합니다.
        const data = await response.json();
        // HTTP 오류이면 detail 메시지를 예외로 변환합니다.
        if (!response.ok) {
            throw new Error(data.detail || "요청 실패");
        }
        // 생성된 답변을 결과 영역에 표시합니다.
        promptResult.textContent = data.answer || "답변 없음";
        // 어떤 설정으로 생성했는지 비교용으로 함께 표시합니다.
        promptConfig.textContent =
            `유형=${data.prompt_type} · 공급자=${data.provider} · ` +
            `temperature=${data.temperature} · top_p=${data.top_p} · ` +
            `few-shot 예시=${data.few_shot_count}개`;
    } catch (error) {
        // 오류 메시지를 결과 영역에 표시합니다.
        promptResult.textContent = `오류: ${error.message}`;
    } finally {
        // 성공·실패와 관계없이 버튼을 다시 활성화합니다.
        promptRunButton.disabled = false;
    }
});

// 페이지가 로드되면 현재 선택값 기준으로 자동 입력을 수행합니다.
applySelectedPreset();
