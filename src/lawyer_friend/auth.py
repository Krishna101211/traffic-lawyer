import streamlit as st
import hashlib
from .memory import memory_store

SALT = "lawyer_friend_2024"


def _hash_password(password: str) -> str:
    return hashlib.sha256(f"{password}{SALT}".encode()).hexdigest()


def _create_user(
    username: str,
    password: str,
    full_name: str,
    phone_number: str = "",
    linkedin_profile: str = "",
):
    import json

    hashed = _hash_password(password)
    user_data = json.dumps(
        {
            "username": username,
            "password": hashed,
            "full_name": full_name,
            "phone_number": phone_number,
            "linkedin_profile": linkedin_profile,
            "is_admin": False,
        }
    )
    memory_store._redis.set(
        f"user:{username}",
        user_data,
        ttl=86400 * 365,
    )


def _user_exists(username: str) -> bool:
    return memory_store._redis.get(f"user:{username}") is not None


def _verify_user(username: str, password: str) -> bool:
    raw = memory_store._redis.get(f"user:{username}")
    if not raw:
        return False
    import json

    user = json.loads(raw)
    return user["password"] == _hash_password(password)


def _get_full_name(username: str) -> str:
    raw = memory_store._redis.get(f"user:{username}")
    if raw:
        import json

        return json.loads(raw).get("full_name", username)
    return username


def _get_user(username: str):
    import json

    raw = memory_store._redis.get(f"user:{username}")
    if raw:
        return json.loads(raw)
    return None


def _is_admin(username: str) -> bool:
    user = _get_user(username)
    if user:
        return user.get("is_admin", False)
    return False


ADMIN_USERNAMES = ["admin", "blocksone"]


def _check_admin(username: str) -> bool:
    if username in ADMIN_USERNAMES:
        return True
    return _is_admin(username)


def show_login_page():
    st.markdown(
        """<style>
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=Inter:wght@300;400;500;600&display=swap');

        html, body, [class*="st-"] {
            font-family: 'Inter', sans-serif !important;
        }

        .login-container {
            max-width: 440px;
            margin: 0 auto;
            padding: 2rem;
        }

        .logo-section {
            text-align: center;
            padding: 2rem 0 1.5rem;
        }

        .logo-icon {
            font-size: 4rem;
            display: block;
            margin-bottom: 0.5rem;
            filter: drop-shadow(0 4px 8px rgba(0,0,0,0.15));
        }

        .brand-title {
            font-family: 'Playfair Display', serif;
            font-size: 2.2rem;
            font-weight: 700;
            color: #1a1a2e;
            letter-spacing: -0.5px;
            margin: 0;
        }

        .brand-subtitle {
            font-size: 0.85rem;
            color: #6b7280;
            margin-top: 0.25rem;
            letter-spacing: 2px;
            text-transform: uppercase;
        }

        .tricolor-bar {
            height: 4px;
            background: linear-gradient(90deg, #FF9933 0%, #FF9933 33%, #FFFFFF 33%, #FFFFFF 66%, #138808 66%, #138808 100%);
            border-radius: 2px;
            margin: 1.5rem 0;
        }

        .login-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 2rem;
            box-shadow: 0 4px 24px rgba(0,0,0,0.06);
        }

        .login-card h2 {
            font-family: 'Playfair Display', serif;
            font-size: 1.4rem;
            font-weight: 600;
            color: #1a1a2e;
            margin: 0 0 1.5rem;
            text-align: center;
        }

        .trust-badges {
            display: flex;
            justify-content: center;
            gap: 1.5rem;
            margin: 1.5rem 0;
            padding: 0.75rem;
            background: #f0fdf4;
            border-radius: 8px;
            border: 1px solid #bbf7d0;
        }

        .trust-badge {
            text-align: center;
            font-size: 0.75rem;
            color: #166534;
        }

        .trust-badge .badge-icon {
            font-size: 1.2rem;
            display: block;
            margin-bottom: 2px;
        }

        .footer-text {
            text-align: center;
            font-size: 0.75rem;
            color: #9ca3af;
            margin-top: 1.5rem;
        }

        .footer-text a {
            color: #6366f1;
            text-decoration: none;
        }

        [data-testid="stTextInput"] label {
            font-weight: 500;
            font-size: 0.85rem;
            color: #374151;
        }

        [data-testid="stTextInput"] input {
            border-radius: 8px !important;
            border: 1px solid #d1d5db !important;
            padding: 0.6rem 0.8rem !important;
        }

        [data-testid="stTextInput"] input:focus {
            border-color: #6366f1 !important;
            box-shadow: 0 0 0 3px rgba(99,102,241,0.1) !important;
        }

        [data-testid="stButton"] button[kind="primary"] {
            background: linear-gradient(135deg, #1e3a5f, #2d5a87) !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.6rem 1.5rem !important;
            font-weight: 500 !important;
            font-size: 0.95rem !important;
            width: 100%;
            transition: all 0.2s ease !important;
        }

        [data-testid="stButton"] button[kind="primary"]:hover {
            background: linear-gradient(135deg, #2d5a87, #1e3a5f) !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(30,58,95,0.3) !important;
        }

        [data-testid="stButton"] button[kind="secondary"] {
            background: #f9fafb !important;
            border: 1px solid #e5e7eb !important;
            border-radius: 8px !important;
            color: #374151 !important;
            font-size: 0.9rem !important;
        }

        [data-testid="stSelectbox"] label {
            font-weight: 500;
            font-size: 0.85rem;
            color: #374151;
        }

        .stAlert [data-baseweb="stAlert"] {
            border-radius: 8px !important;
        }
        </style>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="login-container">
            <div class="logo-section">
                <span class="logo-icon">⚖️</span>
                <h1 class="brand-title">Lawyer Friend</h1>
                <p class="brand-subtitle">Maharashtra Traffic Laws</p>
            </div>

            <div class="tricolor-bar"></div>

            <div class="trust-badges">
                <div class="trust-badge">
                    <span class="badge-icon">📋</span>
                    Motor Vehicle Act
                </div>
                <div class="trust-badge">
                    <span class="badge-icon">🛡️</span>
                    Your Rights
                </div>
                <div class="trust-badge">
                    <span class="badge-icon">⚖️</span>
                    Legal Guidance
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_signup = st.tabs(["🔑 Login", "📝 Create Account"])

    with tab_login:
        st.markdown(
            """
            <div class="login-card">
                <h2>Welcome Back</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )

        username = st.text_input(
            "Mobile Number / Username", placeholder="Enter your mobile number"
        )
        password = st.text_input(
            "Password", type="password", placeholder="Enter your password"
        )

        if st.button(
            "Login to Lawyer Friend", type="primary", use_container_width=True
        ):
            if not username or not password:
                st.error("Please enter both username and password")
            elif not _user_exists(username):
                st.error("Account not found. Please create an account first.")
            elif not _verify_user(username, password):
                st.error("Incorrect password. Please try again.")
            else:
                full_name = _get_full_name(username)
                st.session_state.authenticated = True
                st.session_state.username = username
                st.session_state.full_name = full_name
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)

    with tab_signup:
        st.markdown(
            """
            <div class="login-card">
                <h2>Create Your Account</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )

        new_name = st.text_input(
            "Full Name", placeholder="Enter your full name", key="signup_name"
        )
        new_username = st.text_input(
            "Mobile Number / Username",
            placeholder="Enter your mobile number",
            key="signup_username",
        )
        new_password = st.text_input(
            "Create Password",
            type="password",
            placeholder="Create a strong password",
            key="signup_password",
        )
        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Confirm your password",
            key="signup_confirm",
        )

        if st.button("Create Account", type="primary", use_container_width=True):
            if not new_name or not new_username or not new_password:
                st.error("Please fill in all fields")
            elif len(new_password) < 4:
                st.error("Password must be at least 4 characters")
            elif new_password != confirm_password:
                st.error("Passwords do not match")
            elif _user_exists(new_username):
                st.error("Account already exists. Please login instead.")
            else:
                _create_user(new_username, new_password, new_name)
                st.success("Account created successfully! Please login.")
                st.rerun()

    st.markdown(
        """
        <div class="login-container">
            <p class="footer-text">
                📌 Your data is stored securely and locally. We never share your information.<br>
                ⚖️ Powered by Motor Vehicles Act 1988 & Amendment Act 2019
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def check_auth():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        show_login_page()
        return False

    return True
