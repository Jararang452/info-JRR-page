# -*- coding: utf-8 -*-
import os
import time
import uuid
import csv
import io
from datetime import datetime

import streamlit as st
import pandas as pd
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted, InternalServerError, DeadlineExceeded

st.set_page_config(page_title="감정-맞춤 가사 챗봇", page_icon="🎵", layout="centered")

def get_now_kr():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def init_session():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    if "history" not in st.session_state:
        st.session_state.history = []
    if "log_rows" not in st.session_state:
        st.session_state.log_rows = []

def append_history(role, content):
    st.session_state.history.append({"role": role, "content": content, "time": get_now_kr()})
    if len(st.session_state.history) > 12:
        st.session_state.history = st.session_state.history[-12:]

def configure_api(api_key_text_input):
    api_key = os.environ.get("GOOGLE_API_KEY") or api_key_text_input.strip()
    if not api_key:
        st.warning("API Key가 필요합니다.")
        return None
    genai.configure(api_key=api_key)
    return api_key

def make_model(model_name):
    sys_inst = "정중하고 공감 어린 톤으로, 사용자의 감정에 맞춰 맞춤형 가사를 생성하세요."
    return genai.GenerativeModel(model_name=model_name, system_instruction=sys_inst)

def generate_with_retry(model, contents, max_attempts=4, base_sleep=2.0):
    attempt = 0
    while attempt < max_attempts:
        try:
            return model.generate_content(contents, request_options={"timeout": 90})
        except (ResourceExhausted, InternalServerError, DeadlineExceeded):
            time.sleep(base_sleep * (2 ** attempt))
            attempt += 1
    raise RuntimeError("재시도 실패")

init_session()

with st.sidebar:
    api_key_input = st.text_input("Google API Key", type="password")
    model_name = st.selectbox("모델 선택", ["gemini-2.0-flash", "gemini-2.0-pro"], index=0)
    if st.button("대화 초기화"):
        st.session_state.history = []
        st.success("초기화 완료!")

st.title("🎵 감정-맞춤 가사 생성 챗봇")
st.write("감정을 공감하고, 상황에 맞춘 노랫말을 생성합니다.")

with st.form("lyric_form"):
    emotion = st.text_input("감정", "그리움")
    situation = st.text_area("상황", "밤길을 걷다가 문득 떠올랐어요.")
    style = st.text_input("음악 스타일", "발라드")
    submit = st.form_submit_button("가사 생성")

if submit:
    api_key = configure_api(api_key_input)
    if api_key:
        model = make_model(model_name)
        prompt = f"감정: {emotion}\n상황: {situation}\n스타일: {style}\n공감 → 요약 → A안/훅 → B안/1절~후렴 → 가이드 순으로 출력"
        append_history("user", prompt)
        contents = [{"role": "user", "parts": [prompt]}]
        with st.spinner("가사를 생성 중입니다..."):
            resp = generate_with_retry(model, contents)
            text = resp.text.strip()
            append_history("assistant", text)
            st.markdown("---")
            st.markdown(text)

st.markdown("---")
st.caption("Powered by Gemini API & Streamlit")