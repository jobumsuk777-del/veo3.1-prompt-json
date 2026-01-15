import streamlit as st
import google.generativeai as genai
import json
import os

# --- 1. 설정 및 초기화 ---
st.set_page_config(
    page_title="Veo 3.1 AI 프롬프트 빌더",
    layout="wide",
    page_icon="🎥"
)

# --- API 키 입력 섹션 (사이드바) ---
with st.sidebar:
    st.title("⚙️ 설정")
    st.markdown("Google AI Studio에서 발급받은 API 키를 입력해주세요.")
    
    if 'api_key' not in st.session_state:
        st.session_state.api_key = ''

    api_key_input = st.text_input(
        "Google AI API Key", 
        type="password", 
        value=st.session_state.api_key
    )

    if st.button("API 키 저장"):
        st.session_state.api_key = api_key_input
        st.success("API 키가 저장되었습니다!")
        st.rerun()

# API 키 설정 확인
if not st.session_state.api_key:
    st.info("👈 사이드바에 Google AI API 키를 입력하고 저장해주세요.")
    st.stop()

try:
    genai.configure(api_key=st.session_state.api_key)
except Exception as e:
    st.error(f"API 키 설정 오류: {e}")
    st.stop()

# --- 초기 데이터 상태 ---
INITIAL_STATE = {
    "project_name": "나의 Veo 프로젝트",
    "veo_version": "veo-3.1",
    "output_settings": {
        "duration_seconds": 5,
        "resolution": "1080p",
        "aspect_ratio": "16:9",
        "fps": 24,
    },
    "global_style": {
        "look": "",
        "color_palette": "",
        "mood": "",
    },
    "timeline": [
        {
            "scene_id": 1,
            "elements": {
                "subject": {"description": "", "action": ""},
                "environment": "",
                "lighting": "",
            },
            "camera": {"shot_type": "", "movement": ""},
            "audio": {"dialogue": "", "sfx": "", "ambient_noise": ""},
        },
    ],
    "advanced_settings": {
        "seed": 0,
        "negative_prompt": "",
    },
}

if "veo_data" not in st.session_state:
    st.session_state.veo_data = INITIAL_STATE

# --- 2. Gemini 서비스 함수 ---
def generate_veo_prompt(user_input):
    model = genai.GenerativeModel("gemini-2.0-flash") 
    
    prompt = f"""
    You are an expert video prompt engineer for the Google Veo 3.1 model. 
    Return ONLY valid JSON with this exact structure:
    {{
        "project_name": "string",
        "output_settings": {{"duration_seconds": number, "resolution": "string", "aspect_ratio": "string", "fps": number}},
        "global_style": {{"look": "string", "color_palette": "string", "mood": "string"}},
        "timeline": [{{
            "scene_id": 1,
            "elements": {{"subject": {{"description": "string", "action": "string"}}, "environment": "string", "lighting": "string"}},
            "camera": {{"shot_type": "string", "movement": "string"}},
            "audio": {{"dialogue": "string", "sfx": "string", "ambient_noise": "string"}}
        }}],
        "advanced_settings": {{"seed": 0, "negative_prompt": "string"}}
    }}
    User Idea: "{user_input}"
    """
    
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        st.error(f"생성 중 오류 발생: {e}")
        return None

def translate_part_to_english(data_part, context_desc):
    # gemini-1.5-pro → gemini-2.0-flash로 변경
    model = genai.GenerativeModel("gemini-2.0-flash")
    prompt = f"""
    Translate all string values in the provided JSON object into English.
    This object describes {context_desc}.
    The output MUST be a valid JSON object with the exact same structure.
    Input JSON: {json.dumps(data_part, ensure_ascii=False)}
    """
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        st.error(f"번역 중 오류 발생: {e}")
        return None

# --- 3. UI 구성 ---
st.title("🎥 Veo 3.1 AI 프롬프트 빌더")
st.markdown("자연어 아이디어를 Veo 3.1 전용 JSON 프롬프트로 변환하세요.")
st.divider()

st.subheader("💡 영상 아이디어 입력")
user_input = st.text_area("만들고 싶은 영상에 대해 설명해 주세요...", height=100)

if st.button("✨ AI로 초안 생성", type="primary"):
    if not user_input.strip():
        st.warning("아이디어를 입력해주세요.")
    else:
        with st.spinner("AI가 상세 프롬프트를 생성 중입니다..."):
            result = generate_veo_prompt(user_input)
            if result:
                # 중요한 필드만 업데이트
                for key in ['project_name', 'output_settings', 'global_style', 'timeline', 'advanced_settings']:
                    if key in result:
                        st.session_state.veo_data[key] = result[key]
                st.success("프롬프트가 생성되었습니다! ✨")
                st.rerun()

st.divider()
col_editor, col_preview = st.columns([2, 1])

with col_editor:
    st.subheader("📝 에디터 (Editor)")
    tab_general, tab_style, tab_scene, tab_audio, tab_advanced = st.tabs(["일반", "스타일", "장면", "오디오", "고급"])
    data = st.session_state.veo_data

    with tab_general:
        data['project_name'] = st.text_input("프로젝트 이름", value=data['project_name'])
        c1, c2 = st.columns(2)
        with c1:
            data['output_settings']['duration_seconds'] = st.number_input("길이 (초)", value=data['output_settings']['duration_seconds'])
            data['output_settings']['resolution'] = st.selectbox("해상도", ["1080p", "720p"], index=0)
        with c2:
            data['output_settings']['fps'] = st.number_input("FPS", value=data['output_settings']['fps'])
            data['output_settings']['aspect_ratio'] = st.selectbox("화면 비율", ["16:9", "9:16", "1:1"], index=0)

    with tab_style:
        data['global_style']['look'] = st.text_input("비주얼 스타일", value=data['global_style']['look'])
        data['global_style']['color_palette'] = st.text_input("색상 팔레트", value=data['global_style']['color_palette'])
        data['global_style']['mood'] = st.text_input("분위기", value=data['global_style']['mood'])

    with tab_scene:
        scene = data['timeline'][0]
        if st.button("🇺🇸 영어로 번역 (장면)"):
            with st.spinner("번역 중..."):
                translated = translate_part_to_english(scene, "video scene")
                if translated: 
                    data['timeline'][0] = translated
                    st.rerun()
        scene['elements']['subject']['description'] = st.text_area("피사체 설명", value=scene['elements']['subject']['description'])
        scene['elements']['environment'] = st.text_area("배경", value=scene['elements']['environment'])

    with tab_audio:
        audio = data['timeline'][0]['audio']
        audio['sfx'] = st.text_area("효과음", value=audio['sfx'])

    with tab_advanced:
        data['advanced_settings']['negative_prompt'] = st.text_input("네거티브 프롬프트", value=data['advanced_settings']['negative_prompt'])

with col_preview:
    st.subheader("👀 미리보기 (Preview)")
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    st.code(json_str, language="json")
    st.download_button("💾 JSON 파일 저장", data=json_str, file_name="veo_prompt.json", mime="application/json", use_container_width=True)