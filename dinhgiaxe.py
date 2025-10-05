import streamlit as st
import pandas as pd
import joblib
import numpy as np
from sklearn.preprocessing import LabelEncoder

# --- Load mô hình ---
@st.cache_resource
def load_model():
    model = joblib.load("xgb_Mo_Hinh_Du_Doan_Xe_Kanggle.pkl")
    return model

model = load_model()

# --- Load encoders ---
@st.cache_resource
def load_encoders():
    try:
        encoders = joblib.load("encoders_kanggle.pkl")
        return encoders
    except:
        return None

encoders = load_encoders()

# --- Hàm preprocess input ---
def preprocess_input(df, encoders):
    df_enc = df.copy()
    for col, le in encoders.items():
        if col in df_enc.columns:
            df_enc[col] = df_enc[col].map(lambda s: s if s in le.classes_ else "unknown")
            if "unknown" not in le.classes_:
                le.classes_ = np.append(le.classes_, "unknown")
            df_enc[col] = le.transform(df_enc[col])
    return df_enc

# --- Cột training ---
train_columns = ['carbrand', 'carmodel', 'Location', 'gearbox', 'Tình trạng',
                 'Số Km đã đi', 'Xuất xứ', 'Kiểu dáng', 'Động cơ', 
                 'Màu ngoại thất', 'Màu nội thất', 'Số chỗ ngồi', 'Số cửa', 'carvintage']

# --- Trang định giá ---
def show_dinhgia_page():
    st.header("Định giá xe")
    st.write("Nhập thông tin hoặc upload file CSV để dự đoán giá xe.")

    tab1, tab2 = st.tabs(["📋 Nhập thông tin", "📂 Upload CSV"])

    # --- Tab 1: Nhập tay ---
    with tab1:
        carbrand = st.selectbox("Hãng xe", ["Toyota", "Honda", "Mazda", "Mercedes Benz", "BMW", "Nissan", 
                                            "Kia", "Ford", "Hyundai", "Suzuki", "Audi", "Lexus", "VinFast", "Mitsubishi",
                                            "Subaru", "Chevrolet", "Haval", "Isuzu", "Volkswagen", "Peugeot", "MG", "BYD", 
                                            "Porsche", "LandRover", "Maserati", "Volvo", "Jaguar", "Jeep", "Acura", "Renault","Daewoo", "Mini Cooper","Cadillac", "Lincoln"])
        carmodel = st.text_input("Model (ví dụ: Camry, Civic, ...)")
        mileage = st.number_input("Số Km đã đi", min_value=0, step=1000)
        condition = st.selectbox("Tình trạng", ["Xe mới", "Xe đã dùng"])
        fuel = st.selectbox("Nhiên liệu (Động cơ)", ["Xăng", "Dầu", "Hybrid", "Điện"])
        gearbox = st.selectbox("Hộp số", ["Số tự động", "Số sàn"])
        location = st.text_input("Khu vực (Location)")
        xuatxu = st.text_input("Xuất xứ")
        kieudang = st.selectbox("Kiểu dáng", ['Sedan', 'SUV', 'Van/Minivan', 'Hatchback', 'Bán tải / Pickup',
                                            'Crossover', 'Truck', 'Coupe', 'Convertible/Cabriolet', 'Wagon'])
        mau_ngoai = st.text_input("Màu ngoại thất")
        mau_noi = st.text_input("Màu nội thất")
        socho = st.number_input("Số chỗ ngồi", min_value=2, max_value=60, value=5)
        socua = st.number_input("Số cửa", min_value=2, max_value=6, value=4)
        carvintage = st.number_input("Số năm tuổi (carvintage)", min_value=0, max_value=50, value=5)

        col1, col2, _ = st.columns([1,1,6])
        with col1:
            if st.button("Dự đoán giá"):
                year = 2025 - carvintage
                input_df = pd.DataFrame([{
                    "carbrand": carbrand,
                    "carmodel": carmodel,
                    "Số Km đã đi": mileage,
                    "Tình trạng": condition,
                    "Động cơ": fuel,
                    "gearbox": gearbox,
                    "Location": location,
                    "Xuất xứ": xuatxu,
                    "Kiểu dáng": kieudang,
                    "Màu ngoại thất": mau_ngoai,
                    "Màu nội thất": mau_noi,
                    "Số chỗ ngồi": socho,
                    "Số cửa": socua,
                    "carvintage": carvintage
                }])

                # --- Preprocess ---
                if encoders:
                    X_new = preprocess_input(input_df, encoders)
                else:
                    X_new = input_df

                # --- Chỉ giữ các cột train, đúng thứ tự ---
                X_new = X_new[train_columns]

                # --- Dự đoán ---
                y_pred_log = model.predict(X_new)
                y_pred = np.expm1(y_pred_log)
                st.success(f"💰 Giá ước tính: {y_pred[0]:,.0f} VND")

        with col2:
            if st.button("Trang chủ"):
                st.session_state["nav"] = "Trang chủ"
                st.rerun()

    # --- Tab 2: Upload CSV ---
    with tab2:
        st.write("Upload file CSV chứa thông tin xe.")
        uploaded_file = st.file_uploader("Chọn file CSV", type=["csv"])
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
            st.write("📊 Dữ liệu đã upload:", df.head())

            if st.button("Dự đoán giá cho tất cả xe"):
                if encoders:
                    X_new = preprocess_input(df, encoders)
                else:
                    X_new = df

                X_new = X_new[train_columns]  # giữ đúng cột và thứ tự
                y_pred_log = model.predict(X_new)
                df["predicted_price"] = np.expm1(y_pred_log)
                st.dataframe(df)
