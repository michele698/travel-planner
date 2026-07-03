import streamlit as st
import random

PAGE_SCENES = {
    "login": [
        "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1920&q=95",  # aereo nuvole tramonto
        "https://images.unsplash.com/photo-1531366936337-7c912a4589a7?w=1920&q=95",  # aurora boreale
    ],
    "register": [
        "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1920&q=95",  # montagne svizzere
        "https://images.unsplash.com/photo-1464037866556-6812c9d1c72e?w=1920&q=95",  # cockpit notte
    ],
    "home": [
        "https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=1920&q=95",  # road trip deserto
        "https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?w=1920&q=95",  # lago montagna
    ],
    "create_itinerary": [
        "https://images.unsplash.com/photo-1500835556837-99ac94a94552?w=1920&q=95",  # aereo decollo
        "https://images.unsplash.com/photo-1502791451862-7bd8c1df43a7?w=1920&q=95",  # mappa e bussola
    ],
    "view_itineraries": [
        "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?w=1920&q=95",  # santorini
        "https://images.unsplash.com/photo-1499856871958-5b9627545d1a?w=1920&q=95",  # parigi notte
    ],
    "support_chat": [
        "https://images.unsplash.com/photo-1537996194471-e657df975ab4?w=1920&q=95",  # bali
        "https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?w=1920&q=95",  # maldive notte
    ],
    "timeline": [
        "https://images.unsplash.com/photo-1488085061387-422e29b40080?w=1920&q=95",  # globe travel
        "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1920&q=95",  # spiaggia tropicale
    ],
}


def load_css():
    page = st.session_state.get("page", "login")
    scenes = PAGE_SCENES.get(page, PAGE_SCENES["home"])
    img1, img2 = scenes[0], scenes[1]

    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* ── KEYFRAMES ANIMAZIONI ── */
    @keyframes bgSlide {{
        0%   {{ opacity: 1; transform: scale(1.0); }}
        45%  {{ opacity: 1; transform: scale(1.08); }}
        50%  {{ opacity: 0; transform: scale(1.08); }}
        95%  {{ opacity: 0; transform: scale(1.0); }}
        100% {{ opacity: 1; transform: scale(1.0); }}
    }}
    @keyframes bgSlide2 {{
        0%   {{ opacity: 0; transform: scale(1.08); }}
        45%  {{ opacity: 0; transform: scale(1.08); }}
        50%  {{ opacity: 1; transform: scale(1.0); }}
        95%  {{ opacity: 1; transform: scale(1.08); }}
        100% {{ opacity: 0; transform: scale(1.08); }}
    }}
    @keyframes particleFloat {{
        0%   {{ transform: translateY(0px) translateX(0px) rotate(0deg); opacity: 0.6; }}
        33%  {{ transform: translateY(-30px) translateX(15px) rotate(120deg); opacity: 1; }}
        66%  {{ transform: translateY(-15px) translateX(-10px) rotate(240deg); opacity: 0.8; }}
        100% {{ transform: translateY(0px) translateX(0px) rotate(360deg); opacity: 0.6; }}
    }}
    @keyframes shimmer {{
        0%   {{ background-position: -200% center; }}
        100% {{ background-position: 200% center; }}
    }}
    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(30px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulseGlow {{
        0%, 100% {{ box-shadow: 0 0 20px rgba(100,180,255,0.3); }}
        50%       {{ box-shadow: 0 0 40px rgba(100,180,255,0.7), 0 0 80px rgba(100,180,255,0.3); }}
    }}
    @keyframes planefly {{
        0%   {{ transform: translateX(-120px) translateY(20px) rotate(-5deg); opacity: 0; }}
        10%  {{ opacity: 1; }}
        90%  {{ opacity: 1; }}
        100% {{ transform: translateX(calc(100vw + 120px)) translateY(-40px) rotate(5deg); opacity: 0; }}
    }}
    @keyframes cloudDrift {{
        0%   {{ transform: translateX(0); }}
        100% {{ transform: translateX(-50%); }}
    }}
    @keyframes starTwinkle {{
        0%, 100% {{ opacity: 0.3; transform: scale(1); }}
        50%       {{ opacity: 1;   transform: scale(1.5); }}
    }}

    /* ── BACKGROUND LAYER ── */
    .stApp::before {{
        content: '';
        position: fixed;
        inset: 0;
        background-image: url('{img1}');
        background-size: cover;
        background-position: center;
        animation: bgSlide 16s ease-in-out infinite;
        z-index: -3;
    }}
    .stApp::after {{
        content: '';
        position: fixed;
        inset: 0;
        background-image: url('{img2}');
        background-size: cover;
        background-position: center;
        animation: bgSlide2 16s ease-in-out infinite;
        z-index: -2;
    }}

    /* ── OVERLAY GRADIENTE CINEMATICO ── */
    .stApp {{
        background: linear-gradient(
            160deg,
            rgba(5,10,30,0.65) 0%,
            rgba(10,25,70,0.50) 40%,
            rgba(5,10,30,0.65) 100%
        ) !important;
        font-family: 'Inter', sans-serif;
        min-height: 100vh;
    }}

    /* ── AEREO VOLANTE ── */
    body::before {{
        content: '✈';
        position: fixed;
        top: 18%;
        left: 0;
        font-size: 2.2rem;
        z-index: 9999;
        pointer-events: none;
        animation: planefly 22s linear infinite;
        filter: drop-shadow(0 0 8px rgba(255,255,255,0.8));
    }}

    /* ── PARTICLE DOTS ── */
    body::after {{
        content: '✦ ✧ ⬥ ✦ ✧';
        position: fixed;
        bottom: 12%;
        right: 8%;
        font-size: 1rem;
        color: rgba(255,255,255,0.25);
        letter-spacing: 18px;
        pointer-events: none;
        animation: particleFloat 8s ease-in-out infinite;
        z-index: 9998;
    }}

    /* ── HEADER — minimalista, niente riquadro pesante ── */
    .app-header {{
        background: transparent !important;
        backdrop-filter: none !important;
        border: none !important;
        border-bottom: 1px solid rgba(255,255,255,0.08) !important;
        padding: 1.4rem 2rem 1rem 2rem !important;
        margin-bottom: 2.5rem !important;
        text-align: center !important;
        animation: fadeInUp 0.6s ease both !important;
    }}
    .app-title {{
        font-size: 2.4rem !important;
        font-weight: 800 !important;
        margin: 0 !important;
        letter-spacing: 2px !important;
        background: linear-gradient(90deg, #a8d8ff 0%, #ffffff 45%, #a8d8ff 100%) !important;
        background-size: 200% auto !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        animation: shimmer 5s linear infinite !important;
        text-shadow: none !important;
        filter: drop-shadow(0 0 20px rgba(100,180,255,0.4));
    }}

    /* ── GLASSMORPHISM CARDS ── */
    .custom-card {{
        background: rgba(255,255,255,0.09);
        backdrop-filter: blur(28px);
        -webkit-backdrop-filter: blur(28px);
        border-radius: 24px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 8px 40px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.15);
        border: 1px solid rgba(255,255,255,0.15);
        transition: transform 0.35s cubic-bezier(.34,1.56,.64,1), box-shadow 0.35s ease;
        animation: fadeInUp 0.5s ease both;
        color: white;
    }}
    .custom-card:hover {{
        transform: translateY(-6px) scale(1.01);
        box-shadow: 0 20px 60px rgba(0,0,0,0.5), 0 0 30px rgba(100,180,255,0.15);
    }}

    /* ── TITOLI ── */
    h1, h2, h3, h4, p, label, .stMarkdown, .stMarkdown p {{
        color: #ffffff !important;
        text-shadow: 0 1px 8px rgba(0,0,0,0.5);
    }}

    /* ── FORM ── */
    .stForm {{
        background: rgba(255,255,255,0.07) !important;
        backdrop-filter: blur(24px) !important;
        border-radius: 22px !important;
        border: 1px solid rgba(255,255,255,0.14) !important;
        padding: 1.5rem !important;
        animation: fadeInUp 0.6s ease both;
    }}

    /* ── INPUTS — stile flat underline, niente ovali ── */
    .stTextInput > div,
    .stTextArea > div,
    .stNumberInput > div {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
    }}
    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input {{
        background: rgba(255,255,255,0.06) !important;
        border: none !important;
        border-bottom: 2px solid rgba(255,255,255,0.3) !important;
        border-radius: 10px 10px 0 0 !important;
        color: #ffffff !important;
        font-size: 1rem !important;
        padding: 12px 16px !important;
        transition: all 0.3s ease !important;
        box-shadow: none !important;
        outline: none !important;
    }}
    .stTextInput input:focus,
    .stTextArea textarea:focus,
    .stNumberInput input:focus {{
        background: rgba(255,255,255,0.10) !important;
        border-bottom: 2px solid #64b4ff !important;
        box-shadow: 0 2px 0 0 rgba(100,180,255,0.35) !important;
        outline: none !important;
    }}
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {{
        color: rgba(255,255,255,0.35) !important;
        font-style: italic;
    }}
    /* Rimuovi il box esterno di Streamlit attorno agli input */
    .stTextInput > div > div,
    .stTextArea > div > div,
    .stNumberInput > div > div {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }}
    /* Selectbox */
    .stSelectbox > div > div {{
        background: rgba(255,255,255,0.06) !important;
        border: none !important;
        border-bottom: 2px solid rgba(255,255,255,0.3) !important;
        border-radius: 10px 10px 0 0 !important;
        color: #ffffff !important;
        box-shadow: none !important;
    }}
    /* Labels */
    .stTextInput label,
    .stTextArea label,
    .stNumberInput label,
    .stSelectbox label,
    .stDateInput label {{
        color: rgba(255,255,255,0.75) !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.04em !important;
        text-transform: uppercase !important;
        margin-bottom: 4px !important;
    }}
    /* Date input */
    .stDateInput > div > div > input {{
        background: rgba(255,255,255,0.06) !important;
        border: none !important;
        border-bottom: 2px solid rgba(255,255,255,0.3) !important;
        border-radius: 10px 10px 0 0 !important;
        color: white !important;
        box-shadow: none !important;
    }}

    /* ── PULSANTI ── */
    .stButton > button,
    .stFormSubmitButton > button {{
        background: linear-gradient(135deg, #1a6fcf 0%, #0d4fa3 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.75rem 2rem !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        transition: all 0.3s cubic-bezier(.34,1.56,.64,1) !important;
        box-shadow: 0 4px 20px rgba(13,79,163,0.5) !important;
        width: 100% !important;
        position: relative;
        overflow: hidden;
    }}
    .stButton > button::after,
    .stFormSubmitButton > button::after {{
        content: '';
        position: absolute;
        inset: 0;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent);
        background-size: 200% auto;
        animation: shimmer 3s linear infinite;
    }}
    .stButton > button:hover,
    .stFormSubmitButton > button:hover {{
        transform: translateY(-3px) scale(1.02) !important;
        box-shadow: 0 12px 35px rgba(13,79,163,0.7), 0 0 25px rgba(100,180,255,0.3) !important;
        background: linear-gradient(135deg, #2480e4 0%, #1a6fcf 100%) !important;
    }}

    /* ── MESSAGGI ── */
    .success-message {{
        background: linear-gradient(135deg, rgba(46,204,113,0.8), rgba(39,174,96,0.8));
        backdrop-filter: blur(12px);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 14px;
        text-align: center;
        margin: 1rem 0;
        font-weight: 600;
        border: 1px solid rgba(255,255,255,0.2);
        box-shadow: 0 4px 20px rgba(39,174,96,0.4);
        animation: fadeInUp 0.4s ease both;
    }}
    .error-message {{
        background: linear-gradient(135deg, rgba(231,76,60,0.8), rgba(192,57,43,0.8));
        backdrop-filter: blur(12px);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 14px;
        text-align: center;
        margin: 1rem 0;
        font-weight: 600;
        border: 1px solid rgba(255,255,255,0.2);
        box-shadow: 0 4px 20px rgba(192,57,43,0.4);
        animation: fadeInUp 0.4s ease both;
    }}

    /* ── CHAT ── */
    .chat-container {{
        background: rgba(255,255,255,0.07);
        backdrop-filter: blur(18px);
        border-radius: 20px;
        padding: 1.2rem;
        max-height: 430px;
        overflow-y: auto;
        border: 1px solid rgba(255,255,255,0.14);
    }}
    .chat-message {{
        margin: 0.6rem 0;
        padding: 0.9rem 1.2rem;
        border-radius: 14px;
        max-width: 80%;
        animation: fadeInUp 0.3s ease both;
    }}
    .chat-user {{
        background: linear-gradient(135deg, #1a6fcf, #0d4fa3);
        color: white;
        margin-left: auto;
        text-align: right;
        box-shadow: 0 3px 15px rgba(13,79,163,0.4);
    }}
    .chat-assistant {{
        background: rgba(255,255,255,0.12);
        color: white;
        border: 1px solid rgba(255,255,255,0.18);
    }}

    /* ── CONTAINER NATIVO STREAMLIT ── */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(255,255,255,0.07) !important;
        backdrop-filter: blur(18px) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 20px !important;
        padding: 1.5rem !important;
        animation: fadeInUp 0.5s ease both;
    }}

    /* ── TABS ── */
    .stTabs [data-baseweb="tab-list"] {{
        background: rgba(255,255,255,0.07) !important;
        border-radius: 14px !important;
        padding: 4px !important;
        backdrop-filter: blur(12px) !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        color: rgba(255,255,255,0.7) !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        transition: all 0.3s ease !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(135deg, #1a6fcf, #0d4fa3) !important;
        color: white !important;
        box-shadow: 0 4px 15px rgba(13,79,163,0.5) !important;
    }}

    /* ── ALERTS / INFO ── */
    .stAlert {{
        background: rgba(255,255,255,0.10) !important;
        border: 1px solid rgba(255,255,255,0.2) !important;
        border-radius: 14px !important;
        color: white !important;
        backdrop-filter: blur(12px) !important;
    }}

    /* ── SCROLLBAR CUSTOM ── */
    ::-webkit-scrollbar {{ width: 6px; }}
    ::-webkit-scrollbar-track {{ background: rgba(255,255,255,0.05); border-radius: 3px; }}
    ::-webkit-scrollbar-thumb {{ background: rgba(255,255,255,0.25); border-radius: 3px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: rgba(255,255,255,0.45); }}

    /* ── HIDE BRANDING ── */
    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}
    .stDeployButton {{ display: none; }}
    </style>
    """, unsafe_allow_html=True)
