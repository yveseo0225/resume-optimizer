"""
Word 导出模块 —— 生成格式良好的 .docx 简历文件
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime


def export_to_docx(optimized_text: str, use_template: bool = True, original_filename: str = None) -> bytes:
    """
    将优化后的简历导出为 Word 文档

    Args:
        optimized_text: 优化后的简历文本
        use_template: True=使用简洁模板, False=纯文本
        original_filename: 如果保留原格式，传入原始文件名

    Returns:
        .docx 文件的二进制内容
    """
    doc = Document()

    # 设置默认样式
    style = doc.styles["Normal"]
    style.font.name = "微软雅黑"
    style.font.size = Pt(10.5)
    style.paragraph_format.line_spacing = 1.25

    # 设置页边距
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    if use_template:
        _write_with_template(doc, optimized_text)
    else:
        _write_plain(doc, optimized_text)

    # 保存到内存
    import io
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def _write_with_template(doc: Document, text: str):
    """
    使用简洁模板写入简历内容
    解析文本中的模块标题并应用样式
    """
    lines = text.strip().split("\n")

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        # 检测是否为模块标题
        module_titles = [
            "个人信息", "教育背景", "主要经历", "工作经历", "实习经历",
            "项目经历", "校园经历", "个人技能", "证书技能", "技能",
            "自我评价", "求职意向", "语言能力", "证书",
        ]

        is_title = False
        for title in module_titles:
            if line == title or line.startswith(title):
                is_title = True
                break

        if is_title:
            # 模块标题样式
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(line)
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x44, 0x54, 0x6A)
            i += 1
            continue

        # 检测是否为公司-岗位行（如 "2025.12-2026.04  高途  |  用户运营"）
        if _is_experience_header(line):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            run = p.add_run(line)
            run.bold = True
            run.font.size = Pt(10.5)
            i += 1
            continue

        # 检测是否为 bullet point
        if _is_bullet(line):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(line)
            run.font.size = Pt(10)
            i += 1
            continue

        # 普通行
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.size = Pt(10.5)
        i += 1


def _write_plain(doc: Document, text: str):
    """纯文本写入，不做格式区分"""
    for line in text.strip().split("\n"):
        if line.strip():
            p = doc.add_paragraph()
            run = p.add_run(line.strip())
        else:
            doc.add_paragraph("")


def _is_experience_header(line: str) -> bool:
    """判断是否为经历标题行"""
    indicators = ["|", "用户运营", "用户增长", "产品运营", "新媒体运营",
                  "产品经理", "数据分析", "运营", "实习", "有限公司"]
    return any(ind in line for ind in indicators) and len(line) < 100


def _is_bullet(line: str) -> bool:
    """判断是否为 bullet point"""
    stripped = line.strip()
    return stripped.startswith(("- ", "• ", "· ", "* ", "1.", "2.", "3.", "4.", "5."))


def generate_filename(job_keyword: str = "") -> str:
    """生成导出文件名"""
    date_str = datetime.now().strftime("%Y%m%d")
    if job_keyword:
        return f"优化简历_{date_str}_{job_keyword}.docx"
    return f"优化简历_{date_str}.docx"
