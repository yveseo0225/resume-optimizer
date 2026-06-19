"""
Resume Optimizer — 简历优化工具
Streamlit 主程序
"""
import streamlit as st
import time
from datetime import datetime

from config import MAX_JD_LENGTH, MAX_RESUME_LENGTH
from ai_engine import optimize_resume, extract_jd_keywords
from word_importer import parse_uploaded_file
from word_exporter import export_to_docx, generate_filename
from tips_data import render_tips_panel

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="简历优化工具",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 初始化 Session State
# ============================================================
DEFAULTS = {
    "jd_text": "",
    "resume_text": "",
    "last_optimized": None,
    "chat_history": [],
    "original_resume_text": "",
    "optimize_count": 0,
    "mode": "standard",
    "last_jd_filename": None,        # 防止同一文件重复解析
    "last_resume_filename": None,    # 防止同一文件重复解析
}

for key, default in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ============================================================
# 回调函数
# ============================================================
def on_quick_command(cmd: str):
    """快捷指令按钮"""
    if st.session_state.get("last_optimized") is None:
        st.warning("请先完成一次优化后再使用快捷指令")
        return
    with st.spinner("AI 正在根据你的要求调整..."):
        result = optimize_resume(
            jd_text=st.session_state.jd_text,
            resume_text=st.session_state.resume_text,
            mode=st.session_state.mode,
            extra_instruction=cmd,
        )
        if result["ok"]:
            st.session_state.last_optimized = result
            st.session_state.chat_history.append({"role": "user", "content": cmd})
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": f"已按「{cmd}」调整，请查看更新后的结果。"
            })
            st.session_state.optimize_count += 1
            st.rerun()
        else:
            st.error(f"❌ {result['error']}")


# ============================================================
# 侧边栏
# ============================================================
with st.sidebar:
    st.markdown("### ⚙️ 关于")
    st.markdown(
        "- **AI 模型**：DeepSeek Chat\n"
        "- **技术栈**：Streamlit + Python\n"
        "- **费用**：约 ¥0.05-0.2 / 次优化\n"
    )
    if st.button("🔄 清空对话历史"):
        st.session_state.chat_history = []
        st.session_state.last_optimized = None
        st.rerun()

    render_tips_panel()


# ============================================================
# 主页面
# ============================================================
st.title("📄 简历优化工具")
st.caption("粘贴岗位 JD + 上传你的简历 → AI 自动改写 → 导出 Word，支持多轮对话调整")

# ----- 输入区 -----
col1, col2 = st.columns(2)

with col1:
    st.markdown("#### 📋 岗位 JD")
    # 文件上传
    jd_uploaded = st.file_uploader(
        "上传 JD 文件（.docx / .pdf / .txt）",
        type=["docx", "pdf", "txt"],
        key="jd_uploader",
        label_visibility="collapsed",
    )
    # 上传后自动解析填入 session_state
    if jd_uploaded is not None:
        if st.session_state.last_jd_filename != jd_uploaded.name:
            result = parse_uploaded_file(jd_uploaded.getvalue(), jd_uploaded.name)
            if result["ok"]:
                st.session_state.jd_text = result["text"]
                st.session_state.last_jd_filename = jd_uploaded.name
                st.rerun()  # 强制刷新让 textarea 拿到新值
            else:
                st.error(f"❌ {result['error']}")

    # 文本输入（key 直接绑定到 session_state，不用 value= 参数避免冲突）
    st.text_area(
        "岗位 JD 内容",
        height=200,
        max_chars=MAX_JD_LENGTH,
        placeholder="在此粘贴岗位 JD 描述...\n或上传 .docx / .pdf / .txt 文件自动填入",
        key="jd_text",
        label_visibility="collapsed",
    )
    if st.session_state.jd_text:
        st.caption(f"已输入 {len(st.session_state.jd_text)} 字")

with col2:
    st.markdown("#### 📄 我的简历")
    resume_uploaded = st.file_uploader(
        "上传简历文件（.docx / .pdf / .txt）",
        type=["docx", "pdf", "txt"],
        key="resume_uploader",
        label_visibility="collapsed",
    )
    # 上传后自动解析填入 session_state
    if resume_uploaded is not None:
        if st.session_state.last_resume_filename != resume_uploaded.name:
            result = parse_uploaded_file(resume_uploaded.getvalue(), resume_uploaded.name)
            if result["ok"]:
                st.session_state.resume_text = result["text"]
                st.session_state.last_resume_filename = resume_uploaded.name
                st.rerun()  # 强制刷新让 textarea 拿到新值
            else:
                st.error(f"❌ {result['error']}")

    # 文本输入（key 直接绑定到 session_state）
    st.text_area(
        "简历内容",
        height=200,
        max_chars=MAX_RESUME_LENGTH,
        placeholder="在此粘贴你的简历内容...\n或上传 .docx / .pdf / .txt 文件自动填入",
        key="resume_text",
        label_visibility="collapsed",
    )
    if st.session_state.resume_text:
        st.caption(f"已输入 {len(st.session_state.resume_text)} 字")

# ----- 优化按钮行 -----
c_mode, c_btn, c_empty = st.columns([1, 1, 3])
with c_mode:
    mode = st.selectbox(
        "改写力度",
        options=["standard", "conservative", "aggressive"],
        format_func=lambda x: {"standard": "📝 标准档", "conservative": "🔒 保守档", "aggressive": "🚀 激进档"}[x],
        key="mode_selector",
    )
    st.session_state.mode = mode

with c_btn:
    st.write("")  # spacing
    optimize_btn = st.button("🚀 开始优化", type="primary", use_container_width=True)


# ============================================================
# 执行优化
# ============================================================
if optimize_btn:
    jd = st.session_state.jd_text.strip()
    resume = st.session_state.resume_text.strip()

    if not jd:
        st.error("请先粘贴岗位 JD 或上传 JD 文件")
    elif not resume:
        st.error("请先粘贴简历内容或上传简历文件")
    elif len(jd) < 30:
        st.warning("JD 内容过短（<30字），优化效果可能不佳，建议提供更详细的岗位描述")
    else:
        st.session_state.original_resume_text = resume
        st.session_state.chat_history = []

        with st.spinner("🤖 AI 正在优化中，通常需要 5-15 秒..."):
            start_time = time.time()
            result = optimize_resume(
                jd_text=jd,
                resume_text=resume,
                mode=st.session_state.mode,
            )
            elapsed = time.time() - start_time

        if result["ok"]:
            st.session_state.last_optimized = result
            st.session_state.optimize_count += 1
            st.success(f"✅ 优化完成！耗时 {elapsed:.0f} 秒")
            st.rerun()
        else:
            st.error(f"❌ 优化失败：{result['error']}")


# ============================================================
# 显示优化结果
# ============================================================
if st.session_state.last_optimized is not None:
    result = st.session_state.last_optimized

    st.markdown("---")
    st.markdown("### 📊 优化结果")

    # 导出按钮
    c_export, c_empty2 = st.columns([1, 4])
    with c_export:
        use_template = st.checkbox("使用简洁模板格式", value=True, key="use_template_checkbox")
        export_btn = st.button("📥 导出 Word", type="secondary")

    if export_btn:
        docx_bytes = export_to_docx(
            result["optimized_resume"],
            use_template=use_template,
        )
        filename = generate_filename()
        st.download_button(
            label="📥 点击下载 Word 文件",
            data=docx_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    # 左右对照
    left_col, right_col = st.columns(2)

    with left_col:
        st.markdown("##### 📄 原始简历")
        with st.container(height=500):
            st.text(st.session_state.original_resume_text or st.session_state.resume_text)

    with right_col:
        st.markdown("##### ✨ 优化后简历")
        with st.container(height=500):
            st.markdown(result["optimized_resume"])

    # AI 诊断建议
    if result.get("diagnosis"):
        st.markdown("---")
        st.markdown("### ⚠️ AI 诊断建议")
        diagnosis_cols = st.columns(min(len(result["diagnosis"]), 3))
        for i, d in enumerate(result["diagnosis"]):
            with diagnosis_cols[i % len(diagnosis_cols)]:
                with st.container(border=True):
                    st.caption(f"📌 {d.get('module', '')}")
                    st.markdown(f"**问题**：{d.get('issue', '')}")
                    st.markdown(f"💡 {d.get('suggestion', '')}")

    # 改动摘要
    if result.get("changes"):
        with st.expander("📝 查看改动详情（共 {} 处）".format(len(result["changes"]))):
            for i, change in enumerate(result["changes"], 1):
                st.markdown(f"{i}. {change}")

    # 多轮对话区
    st.markdown("---")
    st.markdown("### 💬 对话调整")

    # 快捷指令
    st.caption("快捷指令：")
    qcol1, qcol2, qcol3 = st.columns(3)
    with qcol1:
        if st.button("🔧 太夸张了，保守一点", use_container_width=True):
            on_quick_command("太夸张了，帮我改得保守一点，不要润色过度")
    with qcol2:
        if st.button("✂️ 精简一点，去掉空话套话", use_container_width=True):
            on_quick_command("精简一点，去掉空话套话，每点控制在1-2行")
    with qcol3:
        if st.button("📈 这段实习再拔高一点", use_container_width=True):
            on_quick_command("把实习经历再拔高一点，增加更多专业表述和数据框架")

    # 自由输入对话
    with st.form(key="chat_form", clear_on_submit=True):
        chat_input = st.text_input(
            "或自由输入调整要求（如：帮我把第二段改得更简洁）",
            placeholder="输入你的调整要求...",
            label_visibility="collapsed",
        )
        chat_send = st.form_submit_button("发送 💬")

    if chat_send and chat_input.strip():
        with st.spinner("AI 正在调整..."):
            result2 = optimize_resume(
                jd_text=st.session_state.jd_text,
                resume_text=st.session_state.resume_text,
                mode=st.session_state.mode,
                extra_instruction=chat_input.strip(),
            )
            if result2["ok"]:
                st.session_state.last_optimized = result2
                st.session_state.chat_history.append({"role": "user", "content": chat_input.strip()})
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"已根据你的要求调整，请查看更新后的结果。"
                })
                st.session_state.optimize_count += 1
                st.rerun()
            else:
                st.error(f"❌ {result2['error']}")

    # 对话历史
    if st.session_state.chat_history:
        with st.expander("💬 对话记录（最近 {} 轮）".format(len(st.session_state.chat_history) // 2)):
            for msg in st.session_state.chat_history[-10:]:
                role_icon = "🫵" if msg["role"] == "user" else "🤖"
                st.markdown(f"{role_icon} **{msg['role']}**: {msg['content']}")

else:
    # 未优化时的引导页
    st.markdown("---")
    st.info("👆 在上方粘贴 JD 和简历内容，点击「开始优化」按钮即可开始。")

    # 显示 JD 关键词（如果已输入 JD）
    if st.session_state.jd_text.strip():
        keywords = extract_jd_keywords(st.session_state.jd_text)
        if keywords:
            st.markdown("##### 🔍 检测到的 JD 关键词")
            st.markdown(" ".join([f"`{kw}`" for kw in keywords]))
