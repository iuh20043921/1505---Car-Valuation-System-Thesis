import streamlit as st
import bcrypt
import re
from pymongo import MongoClient

# --- DB helpers ---
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "dinhgia_db"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
users_col = db["users"]  # collection cho user
cars_col  = db["cars"]   # collection cho dữ liệu xe

def init_db():
    # Đảm bảo có index unique cho email
    users_col.create_index("email", unique=True)

def get_user_by_email(email):
    return users_col.find_one({"email": email})  # None hoặc dict

def create_user(email, password_plain, full_name=""):
    try:
        pw_bytes = password_plain.encode("utf-8")
        hashed = bcrypt.hashpw(pw_bytes, bcrypt.gensalt()).decode("utf-8")
        users_col.insert_one({
            "email": email,
            "password_hash": hashed,
            "full_name": full_name,
        })
        return True, "Tạo tài khoản thành công"
    except Exception as e:
        if "duplicate key" in str(e):
            return False, "Email đã được sử dụng"
        return False, f"Lỗi: {e}"

def verify_password(stored_hash, password_plain):
    try:
        return bcrypt.checkpw(password_plain.encode("utf-8"), stored_hash.encode("utf-8"))
    except Exception:
        return False

# --- Init DB once ---
init_db()

def render_auth_page():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "user_email" not in st.session_state:
        st.session_state.user_email = None
    if "user_name" not in st.session_state:
        st.session_state.user_name = None
    if "nav" not in st.session_state:
        st.session_state.nav = "Trang chủ"

    st.header("Đăng ký / Đăng nhập")

    auth_tab = st.radio("", ["Đăng nhập", "Đăng ký", "Tài khoản"], index=0, horizontal=True)

    if auth_tab == "Đăng nhập":
        st.subheader("Đăng nhập")
        email = st.text_input("Email", value="", placeholder="you@example.com")
        password = st.text_input("Mật khẩu", type="password")
        col1, col2, _ = st.columns([1,1,6])
        with col1:
            if st.button("Đăng nhập"):
                if not email or not password:
                    st.warning("Vui lòng nhập đầy đủ email và mật khẩu")
                else:
                    user = get_user_by_email(email.strip().lower())
                    if user is None:
                        st.error("Email chưa được đăng ký")
                    else:
                        if verify_password(user["password_hash"], password):
                            st.session_state.logged_in = True
                            st.session_state.user_email = user["email"]
                            st.session_state.user_name = user.get("full_name", "")
                            st.success("Đăng nhập thành công")
                            st.session_state.nav = "Trang chủ"
                            st.rerun()
                        else:
                            st.error("Sai mật khẩu")
        with col2:
            if st.button("Trang chủ"):
                st.session_state["nav"] = "Trang chủ"
                st.rerun()

    elif auth_tab == "Đăng ký":
        st.subheader("Tạo tài khoản mới")
        full_name = st.text_input("Họ và tên (tuỳ chọn)")
        email = st.text_input("Email", value="", placeholder="you@example.com")
        password = st.text_input("Mật khẩu", type="password", help="Tối thiểu 6 ký tự")
        password2 = st.text_input("Xác nhận mật khẩu", type="password")
        col1, col2, _ = st.columns([1,1,6])
        with col1:
            if st.button("Đăng ký"):
                email_val = (email or "").strip().lower()
                if not email_val or not password or not password2:
                    st.warning("Vui lòng điền email và mật khẩu")
                elif not re.match(r"[^@]+@[^@]+\.[^@]+", email_val):
                    st.warning("Email không hợp lệ")
                elif len(password) < 6:
                    st.warning("Mật khẩu phải có ít nhất 6 ký tự")
                elif password != password2:
                    st.warning("Mật khẩu xác nhận không khớp")
                else:
                    ok, msg = create_user(email_val, password, full_name.strip())
                    if ok:
                        st.success(msg + ". Bạn có thể đăng nhập ngay bây giờ.")
                    else:
                        st.error(msg)
        with col2:
            if st.button("Trang chủ"):
                st.session_state["nav"] = "Trang chủ"
                st.rerun()

    else:  # Tài khoản
        st.subheader("Thông tin tài khoản")
        if st.session_state.logged_in:
            st.write(f"**Email:** {st.session_state.user_email}")
            st.write(f"**Họ tên:** {st.session_state.user_name}")
            col1, col2, _ = st.columns([1,1,6])
            with col1:
                if st.button("Đăng xuất"):
                    # --- Reset session state ---
                    st.session_state.logged_in = False
                    st.session_state.user_email = None
                    st.session_state.user_name = None
                    st.success("Bạn đã đăng xuất")
                    st.session_state.nav = "Trang chủ"
                    st.experimental_rerun()
            with col2:
                if st.button("Trang chủ"):
                    st.session_state.nav = "Trang chủ"
                    st.experimental_rerun()
        else:
            st.info("Bạn chưa đăng nhập. Vui lòng đăng nhập hoặc đăng ký.")

