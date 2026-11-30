import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from soccer_tracking_data import get_soccer_tracking_data, get_available_matches
from spatial_analysis import SoccerVoronoiAnalyzer
from tactical_explainer import TacticalExplainer

st.set_page_config(
    page_title="سامانه هوشمند تحلیل فوتبال نساجی",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Persian / RTL styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], [data-testid="stAppViewContainer"] {
    font-family: 'Vazirmatn', sans-serif;
}
.stApp { direction: rtl; }
[data-testid="stSidebar"] { direction: rtl; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { text-align: right; }
h1,h2,h3 { text-align: right; }
.metric-card {
    background: linear-gradient(135deg, rgba(20,83,45,.95), rgba(15,23,42,.96));
    padding: 18px; border-radius: 16px; border: 1px solid rgba(255,255,255,.12);
    text-align: center; min-height: 110px;
}
.metric-label { color: #d1fae5; font-size: 14px; }
.metric-value { color: white; font-size: 27px; font-weight: 800; margin-top: 7px; }
.small-note { color: #64748b; font-size: 12px; }
div.stButton > button { border-radius: 10px; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

st.markdown("# ⚽ سامانه هوشمند تحلیل فوتبال")
st.markdown("### 🔴⚪ مرکز تحلیل عملکرد و تاکتیک | پروژه آزمایشی باشگاه نساجی مازندران")
st.caption("نسخه پژوهشی مبتنی بر داده‌های رویدادی و فریم ثابت StatsBomb")

with st.sidebar:
    st.markdown("## 🧭 منوی سامانه")
    page = st.radio(
        "بخش موردنظر را انتخاب کنید",
        ["🏠 داشبورد", "📥 دریافت اطلاعات مسابقه", "🗺️ تحلیل فضایی ورونوی",
         "⚖️ مقایسه دو موقعیت شوت", "🤖 گزارش هوشمند تاکتیکی", "ℹ️ راهنمای استفاده"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("### ⚙️ تنظیمات")
    team_label = st.text_input("نام تیم مورد بررسی", "نساجی مازندران")
    st.caption("برای داده آزمایشی از مسابقات آزاد StatsBomb استفاده می‌شود.")
    if st.button("🧹 پاک‌سازی داده‌های نشست", use_container_width=True):
        for key in ["tracking_df", "analysis_results", "selected_match"]:
            st.session_state.pop(key, None)
        st.rerun()

def metric_card(label, value, icon):
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{icon} {label}</div>'
        f'<div class="metric-value">{value}</div></div>',
        unsafe_allow_html=True
    )

def draw_pitch(fig, title=""):
    # StatsBomb pitch coordinate system: x 0..120, y 0..80
    line = "rgba(255,255,255,0.8)"
    fig.update_layout(
        title=title, xaxis=dict(range=[0,120], showgrid=False, zeroline=False,
                                showticklabels=False, scaleanchor="y", scaleratio=1),
        yaxis=dict(range=[0,80], showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor="#176b3a", paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10,r=10,t=45,b=10), height=570,
        legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"),
    )
    # Outer boundary, halfway line, center circle, boxes and goals
    shapes = [
        dict(type="rect", x0=0,y0=0,x1=120,y1=80,line=dict(color=line,width=2)),
        dict(type="line", x0=60,y0=0,x1=60,y1=80,line=dict(color=line,width=2)),
        dict(type="circle", x0=49,y0=29,x1=71,y1=51,line=dict(color=line,width=2)),
        dict(type="rect", x0=0,y0=18,x1=18,y1=62,line=dict(color=line,width=2)),
        dict(type="rect", x0=102,y0=18,x1=120,y1=62,line=dict(color=line,width=2)),
        dict(type="rect", x0=0,y0=30,x1=6,y1=50,line=dict(color=line,width=2)),
        dict(type="rect", x0=114,y0=30,x1=120,y1=50,line=dict(color=line,width=2)),
    ]
    fig.update_layout(shapes=shapes)
    return fig

@st.cache_data(show_spinner=False, ttl=3600)
def cached_matches():
    return get_available_matches()

def ensure_tracking(match_id):
    if st.session_state.get("selected_match") != match_id or "tracking_df" not in st.session_state:
        with st.spinner("⏳ در حال دریافت رویدادها و موقعیت بازیکنان..."):
            df = get_soccer_tracking_data(int(match_id))
        st.session_state["tracking_df"] = df
        st.session_state["selected_match"] = match_id
        st.session_state.pop("analysis_results", None)
    return st.session_state["tracking_df"]

def run_analysis(df):
    analyzer = SoccerVoronoiAnalyzer()
    results = analyzer.analyze_multiple_shots(df)
    st.session_state["analysis_results"] = results
    return results

if page == "🏠 داشبورد":
    st.markdown("## 📊 نمای کلی سامانه")
    c1,c2,c3,c4 = st.columns(4)
    df = st.session_state.get("tracking_df", pd.DataFrame())
    results = st.session_state.get("analysis_results", [])
    metric_card("تعداد بازیکنان ثبت‌شده", len(df["player_name"].dropna().unique()) if not df.empty else "—", "👥")
    metric_card("موقعیت‌های شوت", df["shot_id"].nunique() if not df.empty else "—", "🎯")
    metric_card("تحلیل‌های انجام‌شده", len(results) if results else "—", "🧠")
    metric_card("وضعیت سامانه", "آماده", "🟢")
    st.markdown("### 🚀 شروع سریع")
    st.info("از منوی سمت راست وارد بخش «دریافت اطلاعات مسابقه» شوید، یک مسابقه انتخاب کنید و سپس تحلیل فضایی را اجرا کنید.")
    st.markdown("### 🧩 اجزای سامانه")
    a,b,c = st.columns(3)
    with a:
        st.markdown("#### 📥 دریافت داده")
        st.write("دریافت رویدادهای شوت و موقعیت بازیکنان از فریم ثابت.")
    with b:
        st.markdown("#### 🗺️ تحلیل فضایی")
        st.write("محاسبه مناطق تحت کنترل بازیکنان و سهم فضایی تیم‌ها.")
    with c:
        st.markdown("#### 🤖 تحلیل هوشمند")
        st.write("تبدیل شاخص‌های عددی به گزارش تاکتیکی قابل فهم.")

elif page == "📥 دریافت اطلاعات مسابقه":
    st.markdown("## 📥 دریافت اطلاعات مسابقه")
    st.write("داده‌ها از مخزن آزاد StatsBomb دریافت می‌شوند. در این نسخه، مسابقات دارای رویداد شوت و فریم ثابت قابل تحلیل هستند.")
    try:
        matches = cached_matches()
        if matches.empty:
            st.warning("فهرست مسابقات دریافت نشد. اتصال اینترنت Codespaces را بررسی کنید.")
        else:
            # Show only useful columns in selector
            matches["display"] = matches.apply(
                lambda r: f'{r.get("competition_name","مسابقه")} | {r.get("season_name","")} | {r.get("home_team","")} - {r.get("away_team","")} | شناسه: {r["match_id"]}', axis=1
            )
            selected = st.selectbox("🏟️ انتخاب مسابقه", matches["display"].tolist())
            match_id = int(matches.loc[matches["display"] == selected, "match_id"].iloc[0])
            if st.button("📡 دریافت اطلاعات این مسابقه", type="primary"):
                df = ensure_tracking(match_id)
                if df.empty:
                    st.warning("برای این مسابقه فریم ثابت قابل استفاده‌ای پیدا نشد.")
                else:
                    st.success(f"اطلاعات {df['shot_id'].nunique()} موقعیت شوت دریافت شد.")
                    st.dataframe(df.head(30), use_container_width=True, hide_index=True)
                    st.download_button("⬇️ دریافت داده‌های استخراج‌شده (CSV)",
                                       df.to_csv(index=False).encode("utf-8-sig"),
                                       file_name=f"statsbomb_tracking_{match_id}.csv",
                                       mime="text/csv")
    except Exception as e:
        st.error(f"خطا در دریافت مسابقات: {e}")
        st.caption("در صورت محدودیت دسترسی، می‌توانید فایل CSV آماده را از بخش زیر بارگذاری کنید.")

    st.divider()
    st.markdown("### 📂 بارگذاری داده آماده")
    uploaded = st.file_uploader("فایل CSV دارای ستون‌های shot_id, player_name, team_name, x, y را انتخاب کنید", type=["csv"])
    if uploaded is not None:
        try:
            df = pd.read_csv(uploaded)
            required = {"shot_id","player_name","team_name","x","y"}
            if not required.issubset(df.columns):
                st.error("ستون‌های ضروری در فایل وجود ندارند.")
            else:
                st.session_state["tracking_df"] = df
                st.session_state["selected_match"] = "uploaded"
                st.success(f"فایل با {len(df)} ردیف بارگذاری شد.")
                st.dataframe(df.head(20), use_container_width=True)
        except Exception as e:
            st.error(f"امکان خواندن فایل وجود ندارد: {e}")

elif page == "🗺️ تحلیل فضایی ورونوی":
    st.markdown("## 🗺️ تحلیل فضایی و مناطق تحت کنترل")
    df = st.session_state.get("tracking_df")
    if df is None or df.empty:
        st.warning("ابتدا اطلاعات یک مسابقه را از بخش دریافت اطلاعات بارگذاری کنید.")
    else:
        if st.button("🧮 اجرای تحلیل ورونوی", type="primary"):
            with st.spinner("در حال محاسبه مناطق تحت کنترل بازیکنان..."):
                results = run_analysis(df)
            st.success(f"تحلیل {len(results)} موقعیت شوت انجام شد.")
        results = st.session_state.get("analysis_results", [])
        if results:
            shot_ids = [r["shot_id"] for r in results]
            chosen = st.selectbox("🎯 انتخاب موقعیت شوت", shot_ids)
            result = next(r for r in results if r["shot_id"] == chosen)
            fig = result["figure"]
            st.plotly_chart(fig, use_container_width=True)
            x1,x2,x3 = st.columns(3)
            metric_card("پوشش کل زمین", f'{result["total_coverage"]:.1f}٪', "📐")
            metric_card("کنترل تیم مهاجم در یک‌سوم حمله", f'{result["attacking_dominance"]:.1f}٪', "🔴")
            metric_card("کنترل تیم مدافع در یک‌سوم حمله", f'{result["defending_dominance"]:.1f}٪', "🔵")
            st.markdown("### 🏅 رتبه‌بندی بازیکنان بر اساس مساحت تحت کنترل")
            st.dataframe(result["player_areas"].sort_values("area", ascending=False),
                         use_container_width=True, hide_index=True)
            st.download_button("⬇️ دانلود نتایج تحلیل CSV",
                               result["player_areas"].to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"voronoi_{chosen}.csv", mime="text/csv")
        else:
            st.info("برای مشاهده نمودار، دکمه اجرای تحلیل ورونوی را انتخاب کنید.")

elif page == "⚖️ مقایسه دو موقعیت شوت":
    st.markdown("## ⚖️ مقایسه دو موقعیت شوت")
    df = st.session_state.get("tracking_df")
    if df is None or df.empty:
        st.warning("ابتدا اطلاعات مسابقه را دریافت یا فایل CSV بارگذاری کنید.")
    else:
        results = st.session_state.get("analysis_results")
        if not results:
            if st.button("🧮 محاسبه تحلیل‌های فضایی", type="primary"):
                results = run_analysis(df)
            else:
                st.info("برای مقایسه، ابتدا تحلیل ورونوی را اجرا کنید.")
                st.stop()
        ids = [r["shot_id"] for r in results]
        left,right = st.columns(2)
        with left:
            id1 = st.selectbox("موقعیت اول", ids, key="compare1")
        with right:
            id2 = st.selectbox("موقعیت دوم", ids, index=min(1,len(ids)-1), key="compare2")
        r1 = next(r for r in results if r["shot_id"] == id1)
        r2 = next(r for r in results if r["shot_id"] == id2)
        col1,col2 = st.columns(2)
        with col1:
            st.plotly_chart(r1["figure"], use_container_width=True)
            st.metric("کنترل مهاجم در یک‌سوم حمله", f'{r1["attacking_dominance"]:.1f}%')
            st.metric("پوشش زمین", f'{r1["total_coverage"]:.1f}%')
        with col2:
            st.plotly_chart(r2["figure"], use_container_width=True)
            st.metric("کنترل مهاجم در یک‌سوم حمله", f'{r2["attacking_dominance"]:.1f}%')
            st.metric("پوشش زمین", f'{r2["total_coverage"]:.1f}%')
        st.markdown("### 📊 مقایسه شاخص‌ها")
        comparison = pd.DataFrame({
            "شاخص": ["کنترل مهاجم در یک‌سوم حمله (%)","کنترل مدافع در یک‌سوم حمله (%)","پوشش کل زمین (%)"],
            "موقعیت اول": [r1["attacking_dominance"],r1["defending_dominance"],r1["total_coverage"]],
            "موقعیت دوم": [r2["attacking_dominance"],r2["defending_dominance"],r2["total_coverage"]],
        })
        st.dataframe(comparison, use_container_width=True, hide_index=True)

elif page == "🤖 گزارش هوشمند تاکتیکی":
    st.markdown("## 🤖 گزارش هوشمند تاکتیکی")
    results = st.session_state.get("analysis_results")
    if not results:
        st.warning("ابتدا داده مسابقه را دریافت و تحلیل ورونوی را اجرا کنید.")
    else:
        selected = st.selectbox("انتخاب موقعیت برای گزارش", [r["shot_id"] for r in results], key="ai_shot")
        result = next(r for r in results if r["shot_id"] == selected)
        st.markdown("### 📌 شاخص‌های تحلیل")
        st.write(f'کنترل تیم مهاجم در یک‌سوم حمله: **{result["attacking_dominance"]:.1f}٪**')
        st.write(f'کنترل تیم مدافع در یک‌سوم حمله: **{result["defending_dominance"]:.1f}٪**')
        api_key = st.text_input("🔑 کلید دسترسی IBM watsonx (اختیاری)", type="password",
                                value=os.getenv("IBM_WATSONX_APIKEY",""))
        project_id = st.text_input("شناسه پروژه IBM watsonx (اختیاری)", value=os.getenv("IBM_WATSONX_PROJECT_ID",""))
        if st.button("✨ تولید گزارش تاکتیکی", type="primary"):
            with st.spinner("در حال تهیه گزارش..."):
                explainer = TacticalExplainer(api_key=api_key or None, project_id=project_id or None)
                explanation = explainer.generate_explanation(result)
            st.markdown("### 📝 تفسیر تاکتیکی")
            st.write(explanation)
            st.download_button("⬇️ دانلود گزارش متنی", explanation,
                               file_name=f"tactical_report_{selected}.txt", mime="text/plain")

elif page == "ℹ️ راهنمای استفاده":
    st.markdown("## ℹ️ راهنمای استفاده")
    st.markdown("""
    **مراحل کار**
    1. از بخش «دریافت اطلاعات مسابقه» یک مسابقه StatsBomb انتخاب کنید.
    2. داده‌های فریم ثابت شوت‌ها استخراج می‌شوند.
    3. در بخش «تحلیل فضایی ورونوی» محاسبه را اجرا کنید.
    4. نمودار زمین، مساحت کنترل بازیکنان و شاخص‌های تسلط فضایی را بررسی کنید.
    5. در بخش «گزارش هوشمند تاکتیکی» تفسیر متنی تولید کنید.

    **محدودیت‌های علمی**
    - فریم ثابت StatsBomb موقعیت بازیکنان را در لحظه رویداد شوت ارائه می‌کند، نه مسیر پیوسته آن‌ها در کل مسابقه.
    - تقسیم‌بندی ورونوی یک تقریب هندسی از نزدیک‌ترین بازیکن و کنترل فضایی است؛ لزوماً معادل مالکیت واقعی یا کنترل تاکتیکی نیست.
    - برای تحلیل سرعت، مسافت و تغییر آرایش در طول زمان به داده ردیابی پیوسته یا استخراج موقعیت از ویدئو نیاز است.
    - تحلیل یک‌سوم حمله در این برنامه مطابق راهنمای پروژه با مرز طولی X > 80 محاسبه می‌شود.
    """)
    st.markdown("### 📚 اجزای فنی")
    st.code("Python + Streamlit + Pandas + StatsBombPy + SciPy + Shapely + Plotly + IBM Granite (اختیاری)", language="text")

st.divider()
st.caption("⚽ نسخه پژوهشی | سامانه هوشمند تحلیل فوتبال | توسعه‌پذیر برای پروژه باشگاه نساجی مازندران")
