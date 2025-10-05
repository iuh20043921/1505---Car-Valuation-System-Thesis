import streamlit as st
import pandas as pd
from pathlib import Path
import html
from Dangnhap_Dangky import render_auth_page, cars_col
from dinhgiaxe import show_dinhgia_page 
import streamlit.components.v1 as components
from rapidfuzz import process, fuzz

# ----- Helper functions -----
def load_sample_cars():
    p = Path("data_new.xlsx")
    if not p.exists():
        raise FileNotFoundError("Không tìm thấy dữ liệu")

    try:
        df = pd.read_excel(p)
    except Exception:
        df = pd.read_csv(p, encoding="utf-8-sig")

    return df

def insert_cars_to_mongodb(df):
    if df.empty:
        return 0
    inserted_count = 0
    for _, row in df.iterrows():
        doc = row.to_dict()
        try:
            cars_col.insert_one(doc)
            inserted_count += 1
        except Exception:
            pass  # bỏ qua duplicate hoặc lỗi khác
    return inserted_count

# ----- Page layout -----
st.set_page_config(page_title="AutoValue - Định giá xe cũ", page_icon="🚗", layout="wide")

# init session
# if 'logged_in' not in st.session_state:
#     st.session_state.logged_in = False
# if 'user_email' not in st.session_state:
#     st.session_state.user_email = None
# if 'user_name' not in st.session_state:
#     st.session_state.user_name = None
# if "show_cars_scroll" not in st.session_state:
#     st.session_state["show_cars_scroll"] = False
# if "nav" not in st.session_state:
#     st.session_state["nav"] = "Trang chủ"

# ----- Initialize session state -----
for key, default in {
    "logged_in": False,
    "user_email": None,
    "user_name": None,
    "nav": "Trang chủ",
    "show_cars_scroll": False,
    "page": 1
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# --- Handle query_params cho navigation ---
query_params = st.query_params
if "nav" in query_params:
    nav_val = query_params["nav"]

    if nav_val == "Xem xe":
        st.session_state["show_cars_scroll"] = True
        st.session_state["nav"] = "Trang chủ"   # quay về trang chủ để hiển thị xe
        # KHÔNG rerun ở đây để giữ script chạy tiếp
        st.query_params.clear()
    elif nav_val in ["Định giá", "Đăng ký/Đăng nhập"]:
        st.session_state["nav"] = nav_val
        st.query_params.clear()
        st.rerun()

# nav = st.session_state.get("nav", "Trang chủ")
nav = st.session_state.nav

# ---------------- Trang chủ ----------------
if nav == "Trang chủ":
    import base64

    def get_base64_of_bin_file(bin_file):
        with open(bin_file, 'rb') as f:
            data = f.read()
        return base64.b64encode(data).decode()

    img_base64 = get_base64_of_bin_file("banner.jpg")

    st.markdown(f"""
    <style>
    body {{
        margin: 0;
        overflow-x: hidden;
    }}
    .hero-banner {{
        background-image: url("data:image/png;base64,{img_base64}");
        background-size: cover;
        background-position: center;
        width: 100vw;
        height: 350px;
        margin-left: -5rem;
        margin-right: 0;
    }}
    .container {{
        max-width: 1200px;
        margin: 0 auto;
        padding: 20px;
    }}
    .button-card {{
        display: inline-block;
        background: white;
        border-radius: 12px;
        padding: 15px 25px;
        margin: 10px;
        font-weight: 500;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        cursor: pointer;
        transition: all 0.2s ease-in-out;
        border: none;
        font-size: 16px;
    }}
    .button-card:hover {{
        transform: scale(1.05);
        box-shadow: 0 6px 12px rgba(0,0,0,0.15);
    }}
    .button-group {{
        display: flex;
        justify-content: center;
        gap: 20px;
        margin-top: -60px;
    }}
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="hero-banner"></div>', unsafe_allow_html=True)
    st.markdown('<div class="container">', unsafe_allow_html=True)

    user_btn_label = st.session_state.user_name if st.session_state.logged_in else "Đăng ký / Đăng nhập"

    st.markdown(f"""
    <div class="button-group">
        <form action="" method="get">
            <button class="button-card" type="submit" name="nav" value="Xem xe">🚗 Xem danh sách xe</button>
        </form>
        <form action="" method="get">
            <button class="button-card" type="submit" name="nav" value="Định giá">⚙️ Định giá xe</button>
        </form>
        <form action="" method="get">
            <button class="button-card" type="submit" name="nav" value="Đăng ký/Đăng nhập">🔑 {user_btn_label}</button>
        </form>
    </div>
    """, unsafe_allow_html=True)

    st.write("---")
    st.markdown('<div id="xe_noi_bat"></div>', unsafe_allow_html=True)
    st.subheader("Xe nổi bật")
    # --- Load dữ liệu xe lên MongoDB nếu collection trống ---
    if cars_col.count_documents({}) == 0:
        df_sample = load_sample_cars()
        insert_cars_to_mongodb(df_sample)

    # --- Query dữ liệu từ MongoDB ---
    df_sample = pd.DataFrame(list(cars_col.find()))
    df_sample["Năm sản xuất"] = pd.Timestamp.now().year - df_sample["carvintage"].astype(int)

    # ---- Bộ lọc ----
    filt_col1, filt_col2, filt_col3 = st.columns([1, 1, 2])
    with filt_col1:
        brand = st.selectbox("Thương hiệu", options=["Tất cả"] + sorted(df_sample['carbrand'].unique().tolist()))
    with filt_col2:
        min_year, max_year = st.slider(
            "Năm sản xuất",
            min_value=int(df_sample['Năm sản xuất'].min()),
            max_value=int(df_sample['Năm sản xuất'].max()),
            value=(int(df_sample['Năm sản xuất'].min()), int(df_sample['Năm sản xuất'].max()))
        )
    with filt_col3:
        q = st.text_input("Tìm theo model hoặc từ khóa")

    df_view = df_sample.copy()
    if brand != "Tất cả":
        df_view = df_view[df_view['carbrand'] == brand]
    df_view = df_view[(df_view['Năm sản xuất'] >= min_year) & (df_view['Năm sản xuất'] <= max_year)]
    if q:
        # df_view = df_view[df_view['carmodel'].str.contains(q, case=False, na=False)]
        # đảm bảo q là string
        q_str = str(q).strip().lower()  # đưa về lowercase
        if q_str == "":
            # nếu rỗng thì giữ nguyên df_view
            pass
        else:
            # 1) tìm exact (contains) - không phân biệt hoa/thường
            mask_exact = df_view['carmodel'].astype(str).str.lower().str.contains(q_str, na=False)

            # 2) fuzzy search
            # chuẩn bị choices (list các model, lowercase) — giữ index để map lại
            choices = df_view['carmodel'].fillna("").astype(str).str.lower().tolist()

            scorer = fuzz.WRatio  # cho phép sai chính tả nhẹ

            try:
                # trả về list (match_string, score, index_in_choices)
                fuzzy_matches = process.extract(q_str, choices, scorer=scorer, limit=50)
            except Exception as e:
                fuzzy_matches = []
                st.warning(f"Fuzzy search thất bại: {e}")

            # ngưỡng điểm
            SCORE_THRESHOLD = 70

            # lấy index trong choices có điểm >= threshold
            idxs = []
            for match, score, idx in fuzzy_matches:
                if score >= SCORE_THRESHOLD:
                    idxs.append(idx)

            # tạo mask fuzzy theo vị trí
            mask_fuzzy = df_view.reset_index().index.isin(idxs)

            # Hybrid: kết hợp OR giữa exact & fuzzy
            try:
                df_view = df_view[mask_exact | mask_fuzzy.values]
            except Exception:
                matched_names = [m[0] for m in fuzzy_matches if m[1] >= SCORE_THRESHOLD]
                df_view = df_view[
                    mask_exact | df_view['carmodel'].astype(str).str.lower().isin(matched_names)
                ]

    # ---- Phân trang ----
    cars_per_page = 9
    total_cars = len(df_view)
    total_pages = max(1, (total_cars - 1) // cars_per_page + 1)

    if "page" not in st.session_state:
        st.session_state.page = 1

    start_idx = (st.session_state.page - 1) * cars_per_page
    end_idx = start_idx + cars_per_page
    df_show = df_view.reset_index(drop=True).iloc[start_idx:end_idx]

    st.markdown("""
    <style>
    .cards-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-top: 16px; }
    .car-card { border: 1px solid #ddd; border-radius: 10px; padding: 12px; text-align: center; box-shadow: 0 2px 6px rgba(0,0,0,0.1); background: #fff; display: flex; flex-direction: column; }
    .car-card img { width: 100%; height: 160px; object-fit: cover; border-radius: 8px; margin-bottom: 8px; }
    .car-card h4 { margin: 6px 0 4px 0; font-size: 16px; }
    .car-card p { margin: 2px 0; font-size: 14px; color: #444; }
    </style>
    """, unsafe_allow_html=True)

    def fmt_price(x):
        try:
            x = float(x)
            return f"{int(x):,}".replace(",", ".")
        except Exception:
            return x if (x is not None) else ""

    cards = ['<div class="cards-grid">']
    for _, row in df_show.iterrows():
        img = row.get('image_url') or 'https://via.placeholder.com/600x360?text=No+Image'
        brand = row.get('carbrand', '') or ''
        model = row.get('carmodel', '') or ''
        year = row.get('Năm sản xuất', '') or ''
        price_raw = row.get('Price', '') or row.get('Price_vn', '')
        price = fmt_price(price_raw)
        condition = row.get('Tình trạng', '') or ''

        name_html = html.escape(f"{brand} {model}".strip())
        condition_html = html.escape(condition)

        card = (
            f'<div class="car-card">'
            f'<img src="{img}" alt="Car image">'
            f'<h4>{name_html}</h4>'
            f'<p><b>Năm:</b> {year}</p>'
            f'<p><b>Giá:</b> {price} VND</p>'
            f'<p><b>Tình trạng:</b> {condition_html}</p>'
            f'</div>'
        )
        cards.append(card)
    cards.append('</div>')
    st.markdown("".join(cards), unsafe_allow_html=True)

    st.markdown(f"<br>", unsafe_allow_html=True)
    col_prev, col_info, col_next = st.columns([1, 16, 1])
    with col_prev:
        if st.button("⬅️") and st.session_state.page > 1:
            st.session_state.page -= 1
    with col_next:
        if st.button("➡️") and st.session_state.page < total_pages:
            st.session_state.page += 1
    with col_info:
        st.markdown(f"<div style='text-align:center; padding-top:6px;'>Trang {st.session_state.page}/{total_pages}</div>", unsafe_allow_html=True)

    # scroll tới xe nổi bật
    if st.session_state.get("show_cars_scroll", False):
        js_code = """
        <script>
        const el = parent.document.getElementById("xe_noi_bat");
        if (el){
            el.scrollIntoView({behavior: "smooth", block: "start"});
        }
        </script>
        """
        components.html(js_code, height=0, width=0)
        st.session_state["show_cars_scroll"] = False

    st.write("---")
    st.markdown("**Ghi chú triển khai:** Bước tiếp theo: 1) xây dựng trang Đăng ký/Đăng nhập (session + hashed passwords), 2) trang XGBoost để upload/nhập thông tin xe và trả về giá ước tính, 3) lưu lịch sử định giá cho user.")

elif nav == "Định giá":
    show_dinhgia_page()

elif nav == "Đăng ký/Đăng nhập":
    render_auth_page()