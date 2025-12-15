import streamlit as st
import random
import numpy as np
import pandas as pd
import os 
import time

# --- 1. 定数とリストの定義 ---

# 【デプロイ対応】クラウド上で自分の場所を自動で特定する設定
try:
    BASE_DIR_PATH = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR_PATH = os.getcwd()

NUMBER_KANJI = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

temp_kanji_list = [
    "一", "右", "雨", "円", "王", "音", "下", "火", "花", "貝", 
    "学", "気", "九", "休", "玉", "金", "空", "月", "犬", "見", 
    "五", "口", "校", "左", "三", "山", "子", "四", "糸", "字", 
    "耳", "七", "車", "手", "十", "出", "女", "小", "上", "森", 
    "人", "水", "正", "生", "青", "夕", "石", "赤", "千", "川", 
    "先", "早", "草", "足", "村", "大", "男", "竹", "中", "虫", 
    "町", "天", "田", "土", "二", "日", "入", "年", "白", "八", 
    "百", "文", "木", "本", "名", "目", "立", "力", "林", "六"
]
remaining_kanji = [k for k in temp_kanji_list if k not in NUMBER_KANJI]
KANJI_1ST_GRADE = NUMBER_KANJI + remaining_kanji

AORI_COMMENTS = [
    "残念！それは2年生の壁でしたね！🙅‍♀️", "まだあなたは幼稚園生ですね！👶 もう一度、初心に戻って考えましょう。",
    "おっと、そこは罠でしたね！タイムマシンで1年生に戻って再勉強だ！🕰️", "不正解！まさか、ここでアウトとは... 周りのチームも驚いていますよ！😲",
    "それは大人の漢字ですね！シンプルに考えましょう！", "うーん、惜しい！もう少しで正解でした。（大嘘）",
    "どんまい！次チームのターン！あなたのミスを彼らがどう生かすか見物ですね😈", "（ブーッという効果音）その漢字は封印されています！別の漢字をどうぞ！",
    "まさかの小学生レベルでつまずくとは... 懇親会後、補習授業ですね！📚", "漢字検定10級のテキストが泣いていますよ！😂"
]

# ファイル名
SOUND_CORRECT_SE_FILE = "ding1212.mp3" 
SOUND_INCORRECT_SE_FILE = "buzzer.mp3" 

# --- 2. ファイルをバイト形式で読み込む関数 ---
@st.cache_data
def load_audio_bytes(file_name):
    """MP3ファイルを読み込み、バイトデータとして返す"""
    
    file_path = os.path.join(BASE_DIR_PATH, file_name)
    
    if not os.path.exists(file_path):
        st.error(f"❌ エラー: 音源ファイルが見つかりません。パス: {file_path}")
        return None
    try:
        with open(file_path, "rb") as f:
            audio_bytes = f.read()
        return audio_bytes
    except Exception as e:
        st.error(f"オーディオ読み込み時の例外エラー: {e}")
        return None

# ファイルを一度読み込んでセッションに保持
DING_BYTES = load_audio_bytes(SOUND_CORRECT_SE_FILE)
BUZZER_BYTES = load_audio_bytes(SOUND_INCORRECT_SE_FILE)

# --- 3. Streamlitの状態管理 ---
if 'used_kanji' not in st.session_state:
    st.session_state.used_kanji = set()
    for kanji in NUMBER_KANJI:
        st.session_state.used_kanji.add(kanji)

# --- 4. メイン画面の構築 ---
st.set_page_config(
    page_title="漢字ゲーム",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- 5. カスタムHTMLで正方形ボードを描画する関数 ---
def render_kanji_board_html():
    
    html_content = """
    <style>
        #kanji-board-table thead { display: none !important; }
        #kanji-board-table td {
            height: 70px !important; 
            width: 10% !important; 
            padding: 0 !important;
            aspect-ratio: 1 / 1; 
            text-align: center;
            vertical-align: middle;
            font-size: 30px;
            font-weight: bold;
            border: 1px solid #ddd;
        }
    </style>
    """
    
    html_content += '<table id="kanji-board-table" style="width: 100%; border-collapse: collapse;">'
    
    kanji_array = np.array(KANJI_1ST_GRADE).reshape(8, 10)
    
    for row in kanji_array:
        html_content += '<tr>'
        for kanji in row:
            if kanji in st.session_state.used_kanji:
                style = 'background-color: #d4edda; color: #155724;'
                text = kanji
            else:
                style = 'background-color: #f8fbfd; color: #adb5bd;'
                text = '？'
            
            html_content += f'<td style="{style}">{text}</td>'
        html_content += '</tr>'
        
    html_content += '</table>'
    
    st.markdown(html_content, unsafe_allow_html=True)

# --- 6. アプリケーションフロー ---

hidden_kanji_count = 80 - len(NUMBER_KANJI)
solved_count = len(st.session_state.used_kanji) - len(NUMBER_KANJI)
st.subheader("📚 懇親会用 1年生漢字ボード (残り: {}/{})".format(hidden_kanji_count - solved_count, hidden_kanji_count))

with st.form("kanji_input_form", clear_on_submit=True):
    st.markdown("#### 回答を入力してください") 
    col1, col2 = st.columns([4, 1])
    with col1:
        input_text = st.text_input("チームの回答を入力:", key="input_text_key", max_chars=10, label_visibility="collapsed")
    with col2:
        submitted = st.form_submit_button("判定！", use_container_width=True)

if submitted and input_text:
    target_kanji = input_text[0] 
    message_col = st.empty()

    if target_kanji in NUMBER_KANJI:
        message_col.warning(f"⚠️ **使用済みです！** 入力: **{target_kanji}**")
        st.markdown("#### **その漢字は最初から公開されています。**")
        
    elif target_kanji in st.session_state.used_kanji:
        message_col.warning(f"⚠️ **重複です！** 入力: **{target_kanji}**")
        st.markdown("#### **その漢字は既に使用済みです。**")
        
    elif target_kanji in KANJI_1ST_GRADE:
        message_col.success(f"⭕️ **正解です！** 入力: **{target_kanji}**")
        st.markdown("## 🎉 **ナイス回答！** 🎉")
        st.session_state.used_kanji.add(target_kanji)
        st.balloons()
        
        if DING_BYTES:
            st.audio(DING_BYTES, format='audio/mp3', autoplay=True, loop=False)
        
        time.sleep(1.5)
        st.rerun() 

    else:
        message_col.error(f"❌ **不正解です！** 入力: **{target_kanji}**")
        st.markdown(f"#### {random.choice(AORI_COMMENTS)}")
        st.balloons()
        
        if BUZZER_BYTES:
            st.audio(BUZZER_BYTES, format='audio/mp3', autoplay=True, loop=False)

st.markdown("---")
render_kanji_board_html()

with st.sidebar:
    if st.button("🚨 キャッシュを強制クリア", use_container_width=True):
        st.cache_data.clear() 
        st.rerun()
    st.markdown("---")
    if st.button("🔴 ゲームボードをリセット（全てクリア）", use_container_width=True):
        st.session_state.used_kanji = set()
        for kanji in NUMBER_KANJI:
            st.session_state.used_kanji.add(kanji)
        st.rerun()