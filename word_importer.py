"""
文件解析模块 —— 支持 .txt / .docx / .pdf 自动提取文本
"""
from docx import Document
from lxml import etree


def parse_uploaded_file(file_bytes, filename: str) -> dict:
    """
    解析上传文件，返回文本内容

    Args:
        file_bytes: 文件二进制内容（BytesIO 或 bytes）
        filename: 文件名

    Returns:
        {"ok": True, "text": "提取的文本内容"}  或  {"ok": False, "error": "..."}
    """
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if suffix == "txt":
        return _parse_txt(file_bytes)
    elif suffix == "docx":
        return _parse_docx(file_bytes)
    elif suffix == "pdf":
        return _parse_pdf(file_bytes)
    else:
        return {"ok": False, "error": f"不支持的文件格式 .{suffix}，请上传 .docx / .pdf / .txt 文件"}


def _parse_txt(file_bytes) -> dict:
    """纯文本文件"""
    try:
        if isinstance(file_bytes, bytes):
            text = file_bytes.decode("utf-8")
        else:
            text = file_bytes.read().decode("utf-8")
        return {"ok": True, "text": text.strip()}
    except UnicodeDecodeError:
        try:
            if isinstance(file_bytes, bytes):
                text = file_bytes.decode("gbk")
            else:
                file_bytes.seek(0)
                text = file_bytes.read().decode("gbk")
            return {"ok": True, "text": text.strip()}
        except Exception as e:
            return {"ok": False, "error": f"无法解码文本文件: {str(e)}"}


def _parse_docx(file_bytes) -> dict:
    """
    解析 Word 文档，包括正文段落 + 表格 + 文本框
    """
    try:
        if hasattr(file_bytes, "read"):
            file_bytes.seek(0)

        doc = Document(file_bytes)
        parts = []

        # 1. 提取 body 中所有段落和文本框
        body = doc.element.body
        for elem in body.iter():
            # 普通段落中的文本
            if elem.tag.endswith("}t"):
                if elem.text and elem.text.strip():
                    parts.append(elem.text)

        # 2. 提取表格
        for table in doc.tables:
            for row in table.rows:
                row_texts = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_texts.append(cell.text.strip())
                if row_texts:
                    parts.append(" | ".join(row_texts))

        # 3. 去重并拼合
        # 因为上面 iter() 会遍历到很多重复的 XML 节点
        # 用更干净的方式重新提取
        clean_parts = []
        for p in doc.paragraphs:
            if p.text.strip():
                clean_parts.append(p.text.strip())

        # 4. 也提取表格
        for table in doc.tables:
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    clean_parts.append(" | ".join(row_texts))

        # 5. 提取文本框（txbxContent）
        for txbx in body.iter("{http://schemas.microsoft.com/office/word/2010/wordprocessingShape}txbx"):
            for t in txbx.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"):
                if t.text and t.text.strip():
                    clean_parts.append(t.text)

        text = "\n".join(clean_parts).strip()

        if not text:
            return {"ok": False, "error": "Word 文件中未提取到文字内容，请确认文件未被加密或损坏"}

        return {"ok": True, "text": text}

    except Exception as e:
        return {"ok": False, "error": f"Word 文件解析失败: {str(e)}"}


def _parse_pdf(file_bytes) -> dict:
    """
    解析 PDF 文件（仅支持文字型 PDF）
    """
    try:
        import pdfplumber
        import io

        if isinstance(file_bytes, bytes):
            f = io.BytesIO(file_bytes)
        else:
            file_bytes.seek(0)
            f = io.BytesIO(file_bytes.read())

        texts = []
        with pdfplumber.open(f) as pdf:
            if len(pdf.pages) == 0:
                return {"ok": False, "error": "PDF 文件为空"}

            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    texts.append(page_text)

            if not texts:
                return {
                    "ok": False,
                    "error": "该 PDF 可能是图片/扫描格式，无法直接提取文字。\n请将文字内容复制粘贴到输入框中。"
                }

            full_text = "\n".join(texts).strip()
            return {"ok": True, "text": full_text}

    except ImportError:
        return {"ok": False, "error": "PDF 解析库未安装，请运行: pip install pdfplumber"}
    except Exception as e:
        return {"ok": False, "error": f"PDF 解析失败: {str(e)}"}
