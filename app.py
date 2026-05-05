import os
import sys
import streamlit as st
import streamlit.components.v1 as components
import random
import re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from lawyer_friend.agent import get_answer
from lawyer_friend.memory import update_profile, clear_session
from lawyer_friend.cache import cache
from lawyer_friend.config import config

st.set_page_config(
    page_title="Lawyer Friend — AI Legal Assistant",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

MAX_FREE_QUESTIONS = config.security.max_questions_per_session
MAX_TOKEN_LIMIT = config.security.max_tokens_per_session

GREETING_PATTERNS = re.compile(
    r"^(hi|hello|hey|howdy|greetings|good\s*(morning|afternoon|evening|night)|"
    r"what'?s\s*up|sup|yo|hola|namaste|namaskar)\b",
    re.IGNORECASE,
)

IDENTITY_PATTERNS = re.compile(
    r"(who\s+are\s+you|what\s+are\s+you|what'?s\s+your\s+name|"
    r"tell\s+me\s+about\s+yourself|introduce\s+yourself|"
    r"what\s+can\s+you\s+do|what\s+do\s+you\s+do|"
    r"are\s+you\s+a+(bot|ai|robot|assistant|lawyer|attorney))",
    re.IGNORECASE,
)

THANK_PATTERNS = re.compile(
    r"^(thanks|thank\s+you|thx|ty|appreciate\s+it|thanks\s+a\s+lot|"
    r"thank\s+you\s+so\s+much|many\s+thanks)\b",
    re.IGNORECASE,
)

BYE_PATTERNS = re.compile(
    r"^(bye|goodbye|see\s+you|later|take\s*care|good\s*night|"
    r"have\s*a\s*good\s*day|cheers|cya|ttyl)\b",
    re.IGNORECASE,
)

INSTANT_GREETING_RESPONSES = [
    "Namaste! Main hoon **Lawyer Friend** — aapka apna legal assistant for Maharashtra traffic rules. Kya madad chahiye aaj?",
    "Hello! **Lawyer Friend** yahan hai aapki seva mein. Traffic rules, fines, licenses — kuch bhi poochein!",
    "Swagat hai! Main **Lawyer Friend** hoon. Bataiye, kya jaanna chahte hain traffic laws ke baare mein?",
    "Hello ji! **Lawyer Friend** at your service. Fines, rules, emergency procedures — sab kuch poochein!",
]

INSTANT_IDENTITY_RESPONSE = (
    "Main hoon **Lawyer Friend** — aapka apna legal assistant jo **Maharashtra Traffic Rules aur Motor Vehicle Laws** mein specialize karta hai.\n\n"
    "**Main aapki kya madad kar sakta hoon:**\n\n"
    "🚦 **Traffic Rules** — Koi bhi traffic rule samjhein simple language mein\n\n"
    "💰 **Fines & Penalties** — Har violation ki exact penalty jaanein\n\n"
    "🚑 **Accident Guide** — Step-by-step emergency guidance\n\n"
    "📋 **Violation Check** — Apni situation batao, legal analysis paayein\n\n"
    "📝 **License & RC** — DL, RC, permits — sab ki guidance\n\n"
    "🛡️ **Aapke Rights** — Traffic police ke saamne aapke rights kya hain\n\n"
    "👮 **Police Misconduct** — Agar officer galat behavior kare toh kya karein\n\n"
    "📢 **Complaints** — Wrong challan challenge karna ya shikayat karna\n\n"
    "Bas poocheye — main jawab doonga!"
)

INSTANT_THANK_RESPONSES = [
    "Aapka swagat hai! Koi bhi aur sawaal ho toh zaroor poochein.",
    "Khushi hui madad karke! Zaroor aur kuch poochna ho toh batayein.",
    "Glad I could help! Yaad rakhein, traffic rules ke baare mein hamesha pooch sakte hain.",
]

INSTANT_BYE_RESPONSES = [
    "Alvida! Safe driving karein aur rules follow karein. Lawyer Friend hamesha yahan hai aapke liye!",
    "Dhanyavaad! Yaad rakhein — safety first. Phir milte hain!",
    "Bye! Safe journey ho aapki. Jab bhi zaroorat ho, Lawyer Friend ko yaad karein!",
]

QUICK_QUESTIONS = [
    {"icon": "🪖", "text": "Bina helmet ke chalane par kitna fine hai?"},
    {"icon": "🚑", "text": "Accident ho gaya toh kya karna chahiye?"},
    {"icon": "👮", "text": "Police officer bribe maang raha hai, kya karu?"},
    {
        "icon": "💰",
        "text": "Officer ne no helmet ke liye Rs 2000 charge kiya, sahi hai?",
    },
    {"icon": "🛡️", "text": "Traffic police ke saamne mere kya rights hain?"},
    {"icon": "📢", "text": "Police officer ke khilaf shikayat kaise karein?"},
    {"icon": "📋", "text": "Wrong e-challan ko kaise challenge karein?"},
    {
        "icon": "📝",
        "text": "Police ne chhota violation ke liye license le liya, ye sahi hai?",
    },
    {"icon": "🍺", "text": "Drunk driving ke penalties kya hain?"},
    {
        "icon": "🚗",
        "text": "Kisi aur gaadi ne mujhe hit kiya aur bhaag gaya, kya karu?",
    },
    {"icon": "📱", "text": "Driving ke dauran phone use karne par kya fine hai?"},
    {"icon": "📄", "text": "Driving license renew kaise karein aur kitna fee hai?"},
]

TIPS = [
    {
        "icon": "💡",
        "title": "Be Specific",
        "desc": "Apna sawaal detail mein poochein — jaise 'Section 129 ke under helmet fine kya hai'",
    },
    {
        "icon": "📸",
        "title": "Evidence Rakhein",
        "desc": "E-challan ka screenshot, dashcam footage, ya witness details rakhein — yeh challenge mein kaam aata hai",
    },
    {
        "icon": "🪪",
        "title": "Documents Sath Mein",
        "desc": "Hamesha DL, RC, aur insurance copy saath rakhein — police check kar sakti hai",
    },
    {
        "icon": "📞",
        "title": "Emergency Numbers",
        "desc": "Police: 100 | Traffic Helpline: 103 | Emergency: 112 | ACB (bribe): 1064",
    },
    {
        "icon": "🔒",
        "title": "Bribe Mat Do",
        "desc": "Bribe dena aur lena dono IPC Section 161 ke under criminal offence hain",
    },
    {
        "icon": "📱",
        "title": "Record Kar Sakte Hain",
        "desc": "Aap traffic police interaction ka video/audio record kar sakte hain apni protection ke liye",
    },
]


def _inject_global_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;0,600;0,700;1,300;1,400;1,500;1,600;1,700&family=Inter:wght@300;400;500;600;700&family=EB+Garamond:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400;1,500;1,600;1,700;1,800&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&display=swap');

        :root {
            --bg-primary: #0a0f1a;
            --bg-secondary: #0e1525;
            --bg-surface: #0f1623;
            --bg-card: #0f1623;
            --bg-card-hover: #1a2440;
            --gold: #d4a843;
            --gold-dim: rgba(212, 168, 67, 0.12);
            --gold-glow: rgba(212, 168, 67, 0.06);
            --saffron: #e8913a;
            --green: #3fb950;
            --text-primary: #e6e1d3;
            --text-secondary: #9a9688;
            --text-muted: #6b7280;
            --border: rgba(30, 45, 74, 0.6);
            --border-subtle: rgba(30, 45, 74, 0.3);
            --glass: rgba(255, 255, 255, 0.015);
            --glass-border: rgba(30, 45, 74, 0.3);
        }

        html, body, [class*="st-"] {
            background-color: var(--bg-primary) !important;
            color: var(--text-primary) !important;
        }

        .stApp {
            background: radial-gradient(ellipse at top right, hsl(222 50% 12%), hsl(222 47% 6%) 60%) !important;
            background-attachment: fixed !important;
            min-height: 100vh;
        }

        .stApp::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background:
                radial-gradient(ellipse at 15% 10%, rgba(212, 168, 67, 0.025) 0%, transparent 50%),
                radial-gradient(ellipse at 85% 80%, rgba(232, 145, 58, 0.015) 0%, transparent 50%);
            pointer-events: none;
            z-index: 0;
        }

        section[data-testid="stSidebar"] {
            background: rgba(10, 15, 26, 0.4) !important;
            backdrop-filter: blur(4px) !important;
            -webkit-backdrop-filter: blur(4px) !important;
            border-right: 1px solid var(--border-subtle) !important;
        }

        section[data-testid="stSidebar"]::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: radial-gradient(ellipse at 50% 0%, rgba(212, 168, 67, 0.03) 0%, transparent 60%);
            pointer-events: none;
        }

        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2rem !important;
            max-width: 920px !important;
        }

        h1, h2, h3, h4, h5, h6, .stHeading {
            color: var(--text-primary) !important;
            font-family: 'Inter', sans-serif !important;
        }

        p, span, div, label {
            color: var(--text-secondary) !important;
        }

        a, a:hover {
            color: var(--gold) !important;
        }

        .stTextInput > div > div > input,
        .stSelectbox > div > div {
            background-color: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
        }

        .stTextInput label, .stSelectbox label {
            color: var(--text-secondary) !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 0.82rem !important;
        }

        .stSelectbox div[data-baseweb="select"] {
            background-color: var(--bg-card) !important;
        }

        .stButton > button {
            background: transparent !important;
            border: 1px solid var(--border-subtle) !important;
            color: var(--text-primary) !important;
            border-radius: 12px !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 0.82rem !important;
            transition: all 0.3s ease !important;
        }

        .stButton > button:hover {
            background: var(--bg-card) !important;
            border-color: var(--gold) !important;
            color: var(--gold) !important;
            box-shadow: 0 8px 30px -8px rgba(212, 168, 67, 0.3) !important;
        }

        .stButton > button:active {
            transform: scale(0.98);
        }

        .stMetric {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
            padding: 0.75rem 1rem !important;
        }

        .stMetric label {
            color: var(--text-muted) !important;
            font-size: 0.72rem !important;
            font-family: 'Inter', sans-serif !important;
        }

        .stMetric [data-testid="stMetricValue"] {
            color: var(--gold) !important;
            font-family: 'Inter', sans-serif !important;
        }

        .stInfo, .stSuccess, .stWarning, .stError {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
            color: var(--text-secondary) !important;
        }

        .stInfo p, .stSuccess p, .stWarning p, .stError p {
            color: var(--text-secondary) !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 0.82rem !important;
            line-height: 1.6 !important;
        }

        .stDivider {
            border-color: var(--border-subtle) !important;
        }

        hr {
            border-color: var(--border-subtle) !important;
        }

        [data-testid="stChatMessage"] {
            background: transparent !important;
            border: none !important;
            padding: 0.75rem 0 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
            font-family: 'Inter', sans-serif !important;
            font-size: 0.88rem !important;
            line-height: 1.75 !important;
            color: var(--text-primary) !important;
            background: rgba(15, 22, 35, 0.4) !important;
            border: 1px solid rgba(30, 45, 74, 0.6) !important;
            border-radius: 12px !important;
            padding: 1.25rem 1.5rem !important;
            backdrop-filter: blur(4px) !important;
            -webkit-backdrop-filter: blur(4px) !important;
            transition: border-color 0.3s ease !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"]:hover {
            border-color: rgba(212, 168, 67, 0.5) !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] p {
            color: var(--text-primary) !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] p:first-child {
            margin-top: 0 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] p:last-child {
            margin-bottom: 0 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] strong {
            color: var(--gold) !important;
            font-weight: 600 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] em {
            color: var(--text-secondary) !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] a {
            color: var(--gold) !important;
            text-decoration: underline !important;
            text-underline-offset: 2px !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] code {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 6px !important;
            padding: 0.15rem 0.4rem !important;
            font-size: 0.82rem !important;
            color: var(--gold) !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] ul,
        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] ol {
            padding-left: 1.2rem !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] li {
            margin-bottom: 0.35rem !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] li::marker {
            color: var(--gold) !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] blockquote {
            border-left: 3px solid var(--gold) !important;
            padding: 0.75rem 1rem !important;
            margin: 0.75rem 0 !important;
            background: rgba(212, 168, 67, 0.04) !important;
            border-radius: 0 8px 8px 0 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] hr {
            border-color: rgba(212, 168, 67, 0.12) !important;
            margin: 1rem 0 !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h1,
        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h2,
        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h3,
        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h4 {
            color: var(--gold) !important;
            font-family: 'Cormorant Garamond', serif !important;
            letter-spacing: 0.5px !important;
            margin-top: 1rem !important;
            margin-bottom: 0.5rem !important;
        }

        [data-testid="stChatMessage"] + [data-testid="stChatMessage"] {
            margin-top: 0.25rem !important;
        }

        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] > div > div > p,
        [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] .stCaption {
            font-size: 0.65rem !important;
            color: var(--text-muted) !important;
            letter-spacing: 1.5px !important;
            text-transform: uppercase !important;
            font-weight: 600 !important;
            margin-top: 0.75rem !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] > div > div > p,
        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] .stCaption {
            color: #9CA3AF !important;
        }

        [data-testid="stChatInputContainer"] {
            background: rgba(15, 22, 35, 0.8) !important;
            backdrop-filter: blur(12px) !important;
            -webkit-backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(30, 45, 74, 0.6) !important;
            border-radius: 16px !important;
            box-shadow: 0 4px 20px -4px rgba(2, 3, 5, 0.6) !important;
            transition: all 0.3s ease !important;
        }

        [data-testid="stChatInputContainer"]:focus-within {
            border-color: rgba(212, 168, 67, 0.4) !important;
            box-shadow: 0 4px 20px -4px rgba(2, 3, 5, 0.6), 0 8px 30px -8px rgba(212, 168, 67, 0.3) !important;
        }

        [data-testid="stChatInput"] textarea {
            background: transparent !important;
            color: var(--text-primary) !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 0.88rem !important;
            padding: 0.75rem 1rem !important;
        }

        [data-testid="stChatInput"] textarea::placeholder {
            color: var(--text-muted) !important;
        }

        .stSidebar [data-testid="stSidebarCollapsedControl"] {
            display: none;
        }

        [data-testid="stSidebar"] .stSelectbox > div > div {
            background-color: var(--bg-card) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
        }

        .stCaption, [data-testid="stCaption"] {
            color: var(--text-muted) !important;
            font-size: 0.7rem !important;
            font-family: 'Inter', sans-serif !important;
        }

        ::-webkit-scrollbar {
            width: 6px;
        }

        ::-webkit-scrollbar-track {
            background: var(--bg-primary);
        }

        ::-webkit-scrollbar-thumb {
            background: var(--bg-card);
            border-radius: 3px;
        }

        ::-webkit-scrollbar-thumb:hover {
            background: var(--bg-card-hover);
        }

        .lf-fade-in {
            animation: lfFadeIn 0.6s ease-out forwards;
            opacity: 0;
        }

        @keyframes lfFadeIn {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .lf-fade-in-delay-1 { animation-delay: 0.1s; }
        .lf-fade-in-delay-2 { animation-delay: 0.2s; }
        .lf-fade-in-delay-3 { animation-delay: 0.3s; }
        .lf-fade-in-delay-4 { animation-delay: 0.4s; }
        .lf-fade-in-delay-5 { animation-delay: 0.5s; }

        .lf-hero {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 72vh;
            text-align: center;
            padding: 2rem 1rem;
            position: relative;
            overflow: hidden;
        }

        .lf-hero::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background:
                radial-gradient(ellipse at 30% 20%, rgba(200, 169, 81, 0.06) 0%, transparent 50%),
                radial-gradient(ellipse at 70% 70%, rgba(255, 153, 51, 0.03) 0%, transparent 50%);
            pointer-events: none;
        }

        .lf-hero-ornament {
            font-family: 'Cormorant Garamond', serif;
            font-size: 0.85rem;
            letter-spacing: 3px;
            color: rgba(212, 168, 67, 0.6);
            text-transform: uppercase;
            margin-bottom: 1.5rem;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.1s forwards;
        }

        .lf-hero-symbols {
            display: flex;
            gap: 0.6rem;
            margin-bottom: 2rem;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.2s forwards;
        }

        .lf-hero-symbol {
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.1rem;
            border-radius: 8px;
            background: rgba(26, 32, 48, 0.5);
            border: 1px solid rgba(255,255,255,0.04);
            animation: lfSymbolFloat 4s ease-in-out infinite;
        }

        .lf-hero-symbol:nth-child(1) { animation-delay: 0s; }
        .lf-hero-symbol:nth-child(2) { animation-delay: 0.3s; }
        .lf-hero-symbol:nth-child(3) { animation-delay: 0.6s; }
        .lf-hero-symbol:nth-child(4) { animation-delay: 0.9s; }
        .lf-hero-symbol:nth-child(5) { animation-delay: 1.2s; }
        .lf-hero-symbol:nth-child(6) { animation-delay: 1.5s; }
        .lf-hero-symbol:nth-child(7) { animation-delay: 1.8s; }

        @keyframes lfSymbolFloat {
            0%, 100% { transform: translateY(0); opacity: 0.5; }
            50% { transform: translateY(-6px); opacity: 0.9; }
        }

        .lf-hero-title {
            font-family: 'Cormorant Garamond', serif;
            font-size: 3.2rem;
            font-weight: 600;
            color: transparent;
            background: linear-gradient(135deg, #e6e1d3 0%, #d4a843 35%, #e6e1d3 55%, #d4a843 85%, #e6e1d3 100%);
            background-size: 300% 300%;
            -webkit-background-clip: text;
            background-clip: text;
            margin: 0 0 0.3rem;
            position: relative;
            z-index: 1;
            letter-spacing: 2px;
            text-transform: uppercase;
            animation: lfTitleShimmer 6s ease-in-out infinite, lfFadeIn 1s ease-out 0.3s forwards;
            opacity: 0;
            filter: drop-shadow(0 4px 20px rgba(212, 168, 67, 0.3));
        }

        @keyframes lfTitleShimmer {
            0%, 100% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
        }

        .lf-hero-divider {
            width: 80px;
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(200,169,81,0.5), transparent);
            margin: 0.8rem auto 1rem;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.4s forwards;
        }

        .lf-hero-subtitle {
            font-family: 'Cormorant Garamond', serif;
            font-size: 1.2rem;
            font-weight: 400;
            font-style: italic;
            color: rgba(212, 168, 67, 0.8);
            margin-bottom: 0.2rem;
            position: relative;
            z-index: 1;
            letter-spacing: 0.5px;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.5s forwards;
        }

        .lf-hero-tagline {
            font-family: 'EB Garamond', serif;
            font-size: 0.68rem;
            font-weight: 400;
            color: rgba(107, 114, 128, 0.7);
            letter-spacing: 3px;
            text-transform: uppercase;
            margin-bottom: 2.2rem;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.6s forwards;
        }

        .lf-hero-progress {
            width: 220px;
            height: 2px;
            background: rgba(255, 255, 255, 0.03);
            border-radius: 2px;
            overflow: hidden;
            margin-bottom: 0.5rem;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.7s forwards;
        }

        .lf-hero-progress-bar {
            height: 100%;
            width: 30%;
            background: linear-gradient(90deg, #e8913a 0%, #d4a843 50%, #3fb950 100%);
            border-radius: 2px;
            animation: lfProgressMove 2.5s ease-in-out infinite;
        }

        @keyframes lfProgressMove {
            0% { width: 0%; margin-left: 0%; }
            50% { width: 45%; margin-left: 28%; }
            100% { width: 0%; margin-left: 100%; }
        }

        .lf-hero-status {
            font-family: 'Inter', sans-serif;
            font-size: 0.6rem;
            font-weight: 500;
            color: rgba(255, 255, 255, 0.15);
            margin-bottom: 2.5rem;
            position: relative;
            z-index: 1;
            letter-spacing: 4px;
            text-transform: uppercase;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 0.8s forwards;
        }

        .lf-hero-tip-card {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            max-width: 460px;
            width: 100%;
            padding: 1rem 1.25rem;
            background: rgba(26, 32, 48, 0.4) !important;
            backdrop-filter: blur(12px) !important;
            -webkit-backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(255,255,255,0.04) !important;
            border-radius: 12px !important;
            box-shadow: 0 4px 20px -4px rgba(0, 0, 0, 0.6) !important;
            box-sizing: border-box;
            position: relative;
            z-index: 1;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 1s forwards;
        }

        .lf-hero-tip-icon {
            font-size: 1.1rem;
            flex-shrink: 0;
        }

        .lf-hero-tip-body {
            font-family: 'Libre Baskerville', serif;
            font-size: 0.7rem;
            color: rgba(241,236,224,0.55);
            line-height: 1.5;
            text-align: left;
        }

        .lf-hero-tip-label {
            font-family: 'Cormorant Garamond', serif;
            font-style: normal;
            font-weight: 600;
            font-size: 0.72rem;
            color: #d4a843;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            margin-right: 2px;
        }

        .lf-hero-prompt {
            font-family: 'Cormorant Garamond', serif;
            font-size: 0.82rem;
            font-style: italic;
            font-weight: 400;
            color: rgba(241, 236, 224, 0.15);
            margin-top: 2rem;
            position: relative;
            z-index: 1;
            animation: lfBlink 2.5s ease-in-out infinite, lfFadeIn 0.8s ease-out 1.2s forwards;
            opacity: 0;
            letter-spacing: 0.5px;
        }

        @keyframes lfBlink {
            0%, 100% { opacity: 0.1; }
            50% { opacity: 0.35; }
        }

        .lf-hero-footer {
            font-family: 'EB Garamond', serif;
            font-size: 0.5rem;
            font-weight: 400;
            font-style: italic;
            color: rgba(255, 255, 255, 0.08);
            margin-top: 0.8rem;
            position: relative;
            z-index: 1;
            letter-spacing: 1.5px;
            opacity: 0;
            animation: lfFadeIn 0.8s ease-out 1.4s forwards;
        }

        .lf-quick-header {
            font-family: 'Inter', sans-serif;
            font-size: 0.72rem;
            color: rgba(200, 169, 81, 0.5);
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .lf-quick-header::after {
            content: '';
            flex: 1;
            height: 1px;
            background: linear-gradient(90deg, rgba(200,169,81,0.12), transparent);
        }

        .lf-chat-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.75rem 0 0.5rem;
            margin-bottom: 0.5rem;
        }

        .lf-header-left {
            display: flex;
            align-items: center;
            gap: 0.65rem;
        }

        .lf-header-logo {
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(200,169,81,0.08);
            border: 1px solid rgba(200,169,81,0.12);
            border-radius: 8px;
            font-size: 1.2rem;
        }

        .lf-header-title {
            font-family: 'Cormorant Garamond', serif;
            font-size: 1.1rem;
            font-weight: 600;
            color: #F1ECE0;
            letter-spacing: 2px;
            text-transform: uppercase;
        }

        .lf-header-subtitle {
            font-family: 'Inter', sans-serif;
            font-size: 0.62rem;
            color: #6B7280;
            margin-top: 1px;
            letter-spacing: 0.5px;
        }

        .lf-header-right {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .lf-user-badge {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.3rem 0.65rem;
            background: rgba(255,255,255,0.02);
            border: 1px solid rgba(255,255,255,0.06);
            border-radius: 16px;
            font-family: 'Inter', sans-serif;
            font-size: 0.72rem;
            color: #9CA3AF;
        }

        .lf-tricolor {
            height: 2px;
            background: linear-gradient(90deg, #FF9933 0%, #FF9933 33%, rgba(255,255,255,0.15) 33%, rgba(255,255,255,0.15) 66%, #138808 66%, #138808 100%);
            border-radius: 2px;
            margin-bottom: 0.75rem;
        }

        .lf-stats-bar {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 0.75rem;
            flex-wrap: wrap;
        }

        .lf-stat-chip {
            display: inline-flex;
            align-items: center;
            gap: 0.25rem;
            padding: 0.2rem 0.55rem;
            border-radius: 8px;
            font-family: 'Inter', sans-serif;
            font-size: 0.65rem;
            font-weight: 500;
            background: rgba(255,255,255,0.02);
            border: 1px solid rgba(255,255,255,0.05);
            color: #6B7280;
        }

        .lf-stat-chip .lf-stat-value {
            color: #9CA3AF;
        }

        .lf-sidebar-brand {
            text-align: center;
            padding: 1rem 0 0.5rem;
            position: relative;
        }

        .lf-sidebar-logo {
            width: 48px;
            height: 48px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: rgba(200,169,81,0.08);
            border: 1px solid rgba(200,169,81,0.12);
            border-radius: 12px;
            font-size: 1.5rem;
            margin-bottom: 0.5rem;
        }

        .lf-sidebar-title {
            font-family: 'Cormorant Garamond', serif;
            font-size: 1rem;
            font-weight: 600;
            color: #F1ECE0;
            letter-spacing: 2px;
            text-transform: uppercase;
            margin: 0.25rem 0;
        }

        .lf-sidebar-version {
            font-family: 'Inter', sans-serif;
            font-size: 0.6rem;
            color: #6B7280;
            letter-spacing: 1px;
        }

        .lf-sidebar-tricolor {
            height: 2px;
            background: linear-gradient(90deg, #FF9933 0%, #FF9933 33%, rgba(255,255,255,0.1) 33%, rgba(255,255,255,0.1) 66%, #138808 66%, #138808 100%);
            border-radius: 2px;
            margin: 0.75rem 0;
        }

        .lf-sidebar-section-title {
            font-family: 'Inter', sans-serif;
            font-size: 0.65rem;
            color: rgba(200, 169, 81, 0.5);
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }

        .lf-sidebar-section-title::after {
            content: '';
            flex: 1;
            height: 1px;
            background: linear-gradient(90deg, rgba(200,169,81,0.12), transparent);
        }

        .lf-sidebar-about {
            font-family: 'Inter', sans-serif;
            font-size: 0.75rem;
            color: #9CA3AF;
            line-height: 1.6;
        }

        .lf-sidebar-about strong {
            color: #C8A951;
            font-weight: 500;
        }

        .lf-sidebar-feature {
            display: flex;
            align-items: center;
            gap: 0.4rem;
            padding: 0.15rem 0;
            font-family: 'Inter', sans-serif;
            font-size: 0.72rem;
            color: #9CA3AF;
        }

        .lf-sidebar-feature-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: rgba(200,169,81,0.15);
            flex-shrink: 0;
        }

        @keyframes lfDotBounce {
            0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
            40% { transform: translateY(-6px); opacity: 1; }
        }

        [data-theme="light"] {
            --bg-primary: #F7F5F0;
            --bg-secondary: #EDEAE3;
            --bg-surface: #FFFFFF;
            --bg-card: #FFFFFF;
            --bg-card-hover: #F0EDE6;
            --gold: #9A7B2C;
            --gold-dim: rgba(154, 123, 44, 0.12);
            --gold-glow: rgba(154, 123, 44, 0.06);
            --saffron: #D97706;
            --green: #15803D;
            --text-primary: #1a1a2e;
            --text-secondary: #4B5563;
            --text-muted: #9CA3AF;
            --border: rgba(30, 45, 74, 0.15);
            --border-subtle: rgba(30, 45, 74, 0.08);
            --glass: rgba(0, 0, 0, 0.02);
            --glass-border: rgba(30, 45, 74, 0.08);
        }

        [data-theme="light"] .stApp {
            background: linear-gradient(170deg, #F7F5F0 0%, #EDEAE3 40%, #F0EDE6 70%, #F7F5F0 100%) !important;
        }

        [data-theme="light"] .stApp::before {
            background:
                radial-gradient(ellipse at 15% 10%, rgba(154, 123, 44, 0.04) 0%, transparent 50%),
                radial-gradient(ellipse at 85% 80%, rgba(217, 119, 6, 0.03) 0%, transparent 50%) !important;
        }

        [data-theme="light"] section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #F7F5F0 0%, #EDEAE3 100%) !important;
            border-right: 1px solid rgba(30, 45, 74, 0.1) !important;
        }

        [data-theme="light"] section[data-testid="stSidebar"]::before {
            background: radial-gradient(ellipse at 50% 0%, rgba(154, 123, 44, 0.04) 0%, transparent 60%) !important;
        }

        [data-theme="light"] .stTextInput > div > div > input,
        [data-theme="light"] .stSelectbox > div > div {
            background-color: #FFFFFF !important;
            color: #1a1a2e !important;
            border: 1px solid rgba(30, 45, 74, 0.15) !important;
        }

        [data-theme="light"] .stButton > button {
            border: 1px solid rgba(30, 45, 74, 0.15) !important;
            color: #1a1a2e !important;
        }

        [data-theme="light"] .stButton > button:hover {
            background: #F0EDE6 !important;
            border-color: #9A7B2C !important;
            color: #9A7B2C !important;
        }

        [data-theme="light"] .stMetric {
            background: #FFFFFF !important;
            border: 1px solid rgba(30, 45, 74, 0.08) !important;
        }

        [data-theme="light"] .stMetric label {
            color: #9CA3AF !important;
        }

        [data-theme="light"] .stMetric [data-testid="stMetricValue"] {
            color: #9A7B2C !important;
        }

        [data-theme="light"] .stInfo,
        [data-theme="light"] .stSuccess,
        [data-theme="light"] .stWarning,
        [data-theme="light"] .stError {
            background: #FFFFFF !important;
            border: 1px solid rgba(30, 45, 74, 0.08) !important;
            color: #4B5563 !important;
        }

        [data-theme="light"] .stInfo p,
        [data-theme="light"] .stSuccess p,
        [data-theme="light"] .stWarning p,
        [data-theme="light"] .stError p {
            color: #4B5563 !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
            color: #1a1a2e !important;
            background: rgba(255, 255, 255, 0.7) !important;
            border: 1px solid rgba(30, 45, 74, 0.15) !important;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04) !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"]:hover {
            border-color: rgba(154, 123, 44, 0.4) !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] p {
            color: #1a1a2e !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] strong {
            color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] em {
            color: #4B5563 !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] a {
            color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] code {
            background: #F0EDE6 !important;
            border: 1px solid rgba(30, 45, 74, 0.08) !important;
            color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] blockquote {
            background: rgba(154, 123, 44, 0.06) !important;
            border-left-color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] li::marker {
            color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h1,
        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h2,
        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h3,
        [data-theme="light"] [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] h4 {
            color: #9A7B2C !important;
        }

        [data-theme="light"] [data-testid="stChatInputContainer"] {
            background: rgba(255, 255, 255, 0.8) !important;
            border: 1px solid rgba(30, 45, 74, 0.15) !important;
            box-shadow: 0 4px 24px rgba(0, 0, 0, 0.06), 0 0 40px rgba(154, 123, 44, 0.03) !important;
        }

        [data-theme="light"] [data-testid="stChatInputContainer"]:focus-within {
            border-color: rgba(154, 123, 44, 0.4) !important;
            box-shadow: 0 4px 24px rgba(0, 0, 0, 0.08), 0 0 50px rgba(154, 123, 44, 0.06) !important;
        }

        [data-theme="light"] [data-testid="stChatInput"] textarea {
            color: #1a1a2e !important;
        }

        [data-theme="light"] [data-testid="stChatInput"] textarea::placeholder {
            color: #9CA3AF !important;
        }

        [data-theme="light"] [data-testid="stSidebar"] .stSelectbox > div > div {
            background-color: #FFFFFF !important;
            border: 1px solid rgba(30, 45, 74, 0.08) !important;
        }

        [data-theme="light"] .lf-hero {
            background: linear-gradient(160deg, #F7F5F0 0%, #EDEAE3 30%, #F0EDE6 60%, #F7F5F0 100%) !important;
        }

        [data-theme="light"] .lf-hero::before {
            background:
                radial-gradient(ellipse at 30% 20%, rgba(154, 123, 44, 0.06) 0%, transparent 50%),
                radial-gradient(ellipse at 70% 70%, rgba(217, 119, 6, 0.03) 0%, transparent 50%) !important;
        }

        [data-theme="light"] .lf-hero-ornament {
            color: rgba(154, 123, 44, 0.4);
        }

        [data-theme="light"] .lf-hero-symbol {
            background: rgba(30, 45, 74, 0.05);
            border-color: rgba(30, 45, 74, 0.08);
        }

        [data-theme="light"] .lf-hero-title {
            background: linear-gradient(135deg, #1a1a2e 0%, #9A7B2C 35%, #1a1a2e 55%, #9A7B2C 85%, #1a1a2e 100%) !important;
            background-size: 300% 300% !important;
            -webkit-background-clip: text !important;
            background-clip: text !important;
        }

        [data-theme="light"] .lf-hero-divider {
            background: linear-gradient(90deg, transparent, rgba(154, 123, 44, 0.4), transparent);
        }

        [data-theme="light"] .lf-hero-subtitle {
            color: rgba(26, 26, 46, 0.5);
        }

        [data-theme="light"] .lf-hero-tagline {
            color: rgba(154, 123, 44, 0.45);
        }

        [data-theme="light"] .lf-hero-progress {
            background: rgba(30, 45, 74, 0.06);
        }

        [data-theme="light"] .lf-hero-status {
            color: rgba(30, 45, 74, 0.25);
        }

        [data-theme="light"] .lf-hero-tip-card {
            background: rgba(255, 255, 255, 0.5) !important;
            border-color: rgba(30, 45, 74, 0.1) !important;
            border-left-color: rgba(154, 123, 44, 0.3);
        }

        [data-theme="light"] .lf-hero-tip-body {
            color: rgba(26, 26, 46, 0.6);
        }

        [data-theme="light"] .lf-hero-tip-label {
            color: #9A7B2C;
        }

        [data-theme="light"] .lf-hero-prompt {
            color: rgba(30, 45, 74, 0.2);
        }

        [data-theme="light"] .lf-hero-footer {
            color: rgba(30, 45, 74, 0.2);
        }

        [data-theme="light"] .lf-tricolor {
            background: linear-gradient(90deg, #D97706 0%, #D97706 33%, rgba(30,45,74,0.08) 33%, rgba(30,45,74,0.08) 66%, #15803D 66%, #15803D 100%) !important;
        }

        [data-theme="light"] .lf-header-logo {
            background: rgba(154, 123, 44, 0.08);
            border-color: rgba(154, 123, 44, 0.15);
        }

        [data-theme="light"] .lf-header-title {
            color: #1a1a2e;
        }

        [data-theme="light"] .lf-header-subtitle {
            color: #9CA3AF;
        }

        [data-theme="light"] .lf-user-badge {
            background: rgba(30, 45, 74, 0.04);
            border-color: rgba(30, 45, 74, 0.1);
            color: #4B5563;
        }

        [data-theme="light"] .lf-stat-chip {
            background: rgba(30, 45, 74, 0.04);
            border-color: rgba(30, 45, 74, 0.08);
            color: #9CA3AF;
        }

        [data-theme="light"] .lf-stat-chip .lf-stat-value {
            color: #4B5563;
        }

        [data-theme="light"] .lf-sidebar-logo {
            background: rgba(154, 123, 44, 0.08);
            border-color: rgba(154, 123, 44, 0.15);
        }

        [data-theme="light"] .lf-sidebar-title {
            color: #1a1a2e;
        }

        [data-theme="light"] .lf-sidebar-version {
            color: #9CA3AF;
        }

        [data-theme="light"] .lf-sidebar-tricolor {
            background: linear-gradient(90deg, #D97706 0%, #D97706 33%, rgba(30,45,74,0.06) 33%, rgba(30,45,74,0.06) 66%, #15803D 66%, #15803D 100%) !important;
        }

        [data-theme="light"] .lf-sidebar-section-title {
            color: rgba(154, 123, 44, 0.6);
        }

        [data-theme="light"] .lf-sidebar-section-title::after {
            background: linear-gradient(90deg, rgba(154, 123, 44, 0.15), transparent);
        }

        [data-theme="light"] .lf-sidebar-about {
            color: #4B5563;
        }

        [data-theme="light"] .lf-sidebar-about strong {
            color: #9A7B2C;
        }

        [data-theme="light"] .lf-sidebar-feature {
            color: #4B5563;
        }

        [data-theme="light"] .lf-sidebar-feature-dot {
            background: rgba(154, 123, 44, 0.15);
        }

        [data-theme="light"] .lf-quick-header {
            color: rgba(154, 123, 44, 0.6);
        }

        [data-theme="light"] .lf-quick-header::after {
            background: linear-gradient(90deg, rgba(154, 123, 44, 0.15), transparent);
        }

        [data-theme="light"] ::-webkit-scrollbar-track {
            background: #F7F5F0;
        }

        [data-theme="light"] ::-webkit-scrollbar-thumb {
            background: #D1D5DB;
        }

        [data-theme="light"] ::-webkit-scrollbar-thumb:hover {
            background: #9CA3AF;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _apply_theme(theme: str):
    js = f"""
    <script>
    (function() {{
        document.documentElement.setAttribute('data-theme', '{theme}');
    }})();
    </script>
    """
    components.html(js, height=0)


def get_instant_response(prompt: str):
    q = prompt.strip()
    if GREETING_PATTERNS.match(q):
        return random.choice(INSTANT_GREETING_RESPONSES)
    if IDENTITY_PATTERNS.search(q):
        return INSTANT_IDENTITY_RESPONSE
    if THANK_PATTERNS.match(q):
        return random.choice(INSTANT_THANK_RESPONSES)
    if BYE_PATTERNS.match(q):
        return random.choice(INSTANT_BYE_RESPONSES)
    return None


def _init_session():
    if "question_count" not in st.session_state:
        st.session_state.question_count = 0
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "total_tokens_used" not in st.session_state:
        st.session_state.total_tokens_used = 0
    if "token_history" not in st.session_state:
        st.session_state.token_history = []
    if "user_language" not in st.session_state:
        st.session_state.user_language = "english"
    if "user_type" not in st.session_state:
        st.session_state.user_type = "two_wheeler"
    if "user_location" not in st.session_state:
        st.session_state.user_location = ""
    if "username" not in st.session_state:
        st.session_state.username = "guest"
    if "full_name" not in st.session_state:
        st.session_state.full_name = "Guest"
    if "theme" not in st.session_state:
        st.session_state.theme = "dark"


def _show_loading_screen():
    tip = random.choice(TIPS)

    st.markdown(
        f"""<div class="lf-hero">
        <div class="lf-hero-ornament">— Justicia Est Lux —</div>
        <div class="lf-hero-symbols">
            <div class="lf-hero-symbol">⚖️</div>
            <div class="lf-hero-symbol">📚</div>
            <div class="lf-hero-symbol">🔍</div>
            <div class="lf-hero-symbol">🛡️</div>
            <div class="lf-hero-symbol">📜</div>
            <div class="lf-hero-symbol">🏛️</div>
            <div class="lf-hero-symbol">📝</div>
        </div>
        <div class="lf-hero-title">Lawyer Friend</div>
        <div class="lf-hero-divider"></div>
        <div class="lf-hero-subtitle">Aapka Apna Legal Assistant</div>
        <div class="lf-hero-tagline">Powered by Intelligence &bull; Built for Justice</div>
        <div class="lf-hero-progress">
            <div class="lf-hero-progress-bar"></div>
        </div>
        <div class="lf-hero-status">System Ready</div>
        <div class="lf-hero-tip-card">
            <span class="lf-hero-tip-icon">{tip["icon"]}</span>
            <span class="lf-hero-tip-body"><em class="lf-hero-tip-label">{tip["title"]}</em> — {tip["desc"]}</span>
        </div>
        <div class="lf-hero-prompt">Neeche apna sawaal poochein ▾</div>
        <div class="lf-hero-footer">v2.0 — Maharashtra Traffic Rules Advisor</div>
        </div>""",
        unsafe_allow_html=True,
    )


def _handle_question(prompt):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown(
            """<div style="display:flex;align-items:center;gap:8px;padding:8px 0;">
                <div style="display:inline-flex;gap:4px;">
                    <span style="width:5px;height:5px;border-radius:50%;background:#C8A951;animation:lfDotBounce 1.4s ease-in-out infinite;"></span>
                    <span style="width:5px;height:5px;border-radius:50%;background:#C8A951;animation:lfDotBounce 1.4s ease-in-out 0.2s infinite;"></span>
                    <span style="width:5px;height:5px;border-radius:50%;background:#C8A951;animation:lfDotBounce 1.4s ease-in-out 0.4s infinite;"></span>
                </div>
                <span style="font-size:0.8rem;color:#6B7280;font-family:'Inter',sans-serif;">Soch raha hoon...</span>
            </div>""",
            unsafe_allow_html=True,
        )

        try:
            instant_response = get_instant_response(prompt)
            if instant_response:
                response = instant_response
                token_usage = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                }
            else:
                response, token_usage = get_answer(
                    prompt,
                    session_id=st.session_state.session_id,
                )

            message_placeholder.markdown(response)

            t = token_usage
            if t["total_tokens"] > 0:
                st.caption(
                    f"Tokens: {t['prompt_tokens']:,} in + {t['completion_tokens']:,} out = {t['total_tokens']:,} total"
                )

            st.session_state.messages.append(
                {"role": "assistant", "content": response, "tokens": token_usage}
            )
            st.session_state.question_count += 1
            if token_usage["total_tokens"] > 0:
                st.session_state.total_tokens_used += token_usage["total_tokens"]
                st.session_state.token_history.append(token_usage["total_tokens"])
        except Exception as e:
            st.error(f"Error: {e}")
            message_placeholder.markdown(
                "Maaf kijiye, kuch error aaya hai. Kripya dobara try karein."
            )


def _build_quick_questions(limit_reached):
    st.markdown(
        '<div class="lf-quick-header">Frequently Asked</div>', unsafe_allow_html=True
    )

    cols = st.columns(2)
    for i, q in enumerate(QUICK_QUESTIONS):
        with cols[i % 2]:
            if st.button(
                f"{q['icon']}  {q['text']}",
                key=f"quick_{i}",
                use_container_width=True,
                disabled=limit_reached,
            ):
                _handle_question(q["text"])
                st.rerun()


def _build_chat_header(full_name):
    stats_q = st.session_state.question_count
    stats_t = st.session_state.total_tokens_used

    st.markdown(
        f"""<div class="lf-tricolor"></div>
        <div class="lf-chat-header">
            <div class="lf-header-left">
                <div class="lf-header-logo">⚖️</div>
                <div>
                    <div class="lf-header-title">Lawyer Friend</div>
                    <div class="lf-header-subtitle">Maharashtra Traffic Laws &bull; AI-Powered Legal Assistant</div>
                </div>
            </div>
            <div class="lf-header-right">
                <div class="lf-user-badge">👤 {full_name}</div>
            </div>
        </div>
        <div class="lf-stats-bar">
            <span class="lf-stat-chip">💬 <span class="lf-stat-value">{stats_q} questions</span></span>
            <span class="lf-stat-chip">📊 <span class="lf-stat-value">{stats_t:,} tokens</span></span>
            <span class="lf-stat-chip">⚡ <span class="lf-stat-value">{cache.size} cached</span></span>
        </div>""",
        unsafe_allow_html=True,
    )


def _build_sidebar(full_name, remaining, limit_reached):
    with st.sidebar:
        st.markdown(
            """<div class="lf-sidebar-brand">
                <div class="lf-sidebar-logo">⚖️</div>
                <div class="lf-sidebar-title">Lawyer Friend</div>
                <div class="lf-sidebar-version">v2.0 — Production Ready</div>
            </div>
            <div class="lf-sidebar-tricolor"></div>""",
            unsafe_allow_html=True,
        )

        is_dark = st.toggle(
            "Dark Mode", value=(st.session_state.theme == "dark"), key="theme_toggle"
        )
        new_theme = "dark" if is_dark else "light"
        if new_theme != st.session_state.theme:
            st.session_state.theme = new_theme
            st.rerun()
        _apply_theme(st.session_state.theme)

        st.markdown(
            '<div class="lf-sidebar-section"><div class="lf-sidebar-section-title">Personalize</div></div>',
            unsafe_allow_html=True,
        )

        language = st.selectbox(
            "Language",
            options=config.supported_languages,
            index=config.supported_languages.index(st.session_state.user_language),
            key="lang_select",
        )
        if language != st.session_state.user_language:
            st.session_state.user_language = language
            update_profile(st.session_state.session_id, language=language)

        user_type_labels = {
            "two_wheeler": "Two-Wheeler",
            "four_wheeler": "Four-Wheeler",
            "commercial": "Commercial Vehicle",
            "pedestrian": "Pedestrian",
        }
        user_type = st.selectbox(
            "Vehicle Type",
            options=list(user_type_labels.keys()),
            format_func=lambda x: user_type_labels[x],
            index=list(user_type_labels.keys()).index(st.session_state.user_type),
            key="type_select",
        )
        if user_type != st.session_state.user_type:
            st.session_state.user_type = user_type
            update_profile(st.session_state.session_id, user_type=user_type)

        location = st.text_input(
            "City (optional)",
            value=st.session_state.user_location,
            placeholder="e.g., Mumbai, Pune, Nagpur",
            key="location_input",
        )
        if location != st.session_state.user_location:
            st.session_state.user_location = location
            update_profile(st.session_state.session_id, location=location or "")

        st.divider()

        st.markdown(
            '<div class="lf-sidebar-section"><div class="lf-sidebar-section-title">Usage</div></div>',
            unsafe_allow_html=True,
        )

        if limit_reached:
            st.error("Daily limit reached. Kal dobara aayein.")
        else:
            st.metric(label="Questions Left", value=remaining)

        total = st.session_state.total_tokens_used
        if total:
            avg = total // len(st.session_state.token_history)
            st.metric(label="Avg Tokens/Q", value=f"{avg:,}")

        st.divider()

        st.markdown(
            '<div class="lf-sidebar-section"><div class="lf-sidebar-section-title">Actions</div></div>',
            unsafe_allow_html=True,
        )

        if st.button("Reset Chat", use_container_width=True):
            clear_session(st.session_state.session_id)
            st.session_state.question_count = 0
            st.session_state.total_tokens_used = 0
            st.session_state.token_history = []
            st.session_state.messages = []
            cache.clear()
            st.rerun()

        if st.button("Clear Cache", use_container_width=True):
            cache.clear()
            st.rerun()

        st.divider()

        st.markdown(
            """<div class="lf-sidebar-section">
                <div class="lf-sidebar-section-title">About</div>
                <div class="lf-sidebar-about">
                    <strong>Lawyer Friend</strong> — your personal legal assistant for Maharashtra Traffic Rules.
                </div>
            </div>
            <div style="margin-top:0.5rem;">
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Motor Vehicle Act 1988 & 2019</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Hybrid AI Search (Vector + Keyword)</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Source Citations with Sections</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Rights & Police Misconduct Help</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Multi-language Support</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Conversation Memory</div>
                <div class="lf-sidebar-feature"><div class="lf-sidebar-feature-dot"></div> Response Caching</div>
            </div>
            <div style="margin-top:0.75rem;">
                <div class="lf-sidebar-section-title">Tech Stack</div>
                <div style="font-family:'Inter',sans-serif;font-size:0.65rem;color:#6B7280;line-height:1.8;">
                    LangGraph + LangChain<br>
                    Groq (Llama 3.3 70B)<br>
                    BGE-large Embeddings<br>
                    ChromaDB + Redis
                </div>
            </div>""",
            unsafe_allow_html=True,
        )

        st.divider()

        if st.button("Logout", use_container_width=True, key="logout_action"):
            st.session_state.clear()
            st.rerun()


def show_main_app():
    _inject_global_styles()
    _init_session()
    _apply_theme(st.session_state.theme)

    if "session_id" not in st.session_state:
        st.session_state.session_id = st.session_state.username

    full_name = st.session_state.get("full_name", st.session_state.username)
    remaining = MAX_FREE_QUESTIONS - st.session_state.question_count
    limit_reached = remaining <= 0

    if not st.session_state.messages:
        _show_loading_screen()
        _build_quick_questions(limit_reached)

        prompt = st.chat_input(
            "Apna sawaal yahan likhein... (e.g., helmet fine kya hai?)",
            disabled=limit_reached,
        )
        if prompt:
            _handle_question(prompt)

        _build_sidebar(full_name, remaining, limit_reached)
        return

    _build_chat_header(full_name)

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "tokens" in message and message["role"] == "assistant":
                t = message["tokens"]
                if t["total_tokens"] > 0:
                    st.caption(
                        f"Tokens: {t['prompt_tokens']:,} in + {t['completion_tokens']:,} out = {t['total_tokens']:,} total"
                    )

    if prompt := st.chat_input(
        "Apna sawaal yahan likhein... (e.g., helmet fine kya hai?)",
        disabled=limit_reached,
    ):
        _handle_question(prompt)

    _build_sidebar(full_name, remaining, limit_reached)


def main():
    show_main_app()


if __name__ == "__main__":
    main()
