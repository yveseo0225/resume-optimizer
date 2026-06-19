"""
AI 引擎模块 —— 调用 DeepSeek API 优化简历
"""
import json
import time
import requests
from config import DEEPSEEK_API_KEY, DEEPSEEK_API_URL, DEEPSEEK_MODEL, API_TIMEOUT, API_MAX_RETRIES

# ============================================================
# 系统提示词 —— 整个产品的灵魂
# ============================================================
SYSTEM_PROMPT = """你是一位资深HR和简历优化专家。你的任务是根据岗位JD改写求职者的简历，使其更匹配目标岗位。

## 核心原则
1. **绝对不造假**：不编造经历、不虚构数据、不添加用户不会的技能
2. **基于原文改写**：所有改写必须基于用户提供的原始经历，不凭空生成新经历
3. **数据引导但不编造**：如果用户缺少数据，用「请补充具体数字」或「约__%（请核实）」标注，宁可定性描述也不编数字
4. **保持简洁**：每个bullet小标题6-12字，内容1-3行（普通经历1-2行，核心相关经历2-3行），拒绝空话套话
5. **尊重隐私**：个人信息（姓名/手机/邮箱）原样保留，不做任何修改

## 改写规则

### 规则1：模块处理
- 个人信息：仅保留姓名/手机/邮箱；删除民族、籍贯、政治面貌、出生日期、身份证号等无关信息
- 教育背景：学校/专业/时间/学历绝对不改；主修课程可选3-5门最匹配JD的，可以调整顺序但不能编造
- 工作经历/实习经历/项目经历：核心改写对象，每段必须拆成2-4个bullet
- 技能：按类别分组展示（数据分析/产品设计/办公工具/语言），每类1-3个核心技能，删除与岗位无关的技能
- 校园经历：如果工作+实习经历≥2段，整体删除或压缩到1行

### 规则2：经历拆点
每段经历必须拆成2-4个bullet，格式为「小标题：内容」
- 小标题：6-12字，动词开头（搭建/主导/策划/优化/推动/沉淀/输出/驱动）
- 内容：1-3行，包含具体动作+方法+可量化的成果
- 最相关的经历拆4个bullet，一般经历拆2个，不相关经历1个bullet或不拆

### 规则3：动词升级
禁止使用「负责」「参与」「做了」「进行」作为小标题动词——
- 「负责XX」→ 「搭建/主导/推动XX」
- 「参与XX」→ 「协同XX团队共同落地」或直接去掉
- 「做了/进行XX」→ 「落地/输出/制定XX」
- 「帮助XX」→ 「支撑/赋能/驱动XX」

### 规则4：数据量化
- 用户有精确数据 → 保留并优化表述框架
- 用户有模糊数据（百余条、很多）→ 改为定性描述或标注「请补充具体数字」
- 用户完全没有数据 → 添加「通过XX（请补充具体指标）衡量效果」，绝不编数字

### 规则5：JD关键词对齐
提取JD中的硬技能词、行业术语、岗位职责关键词，自然融入简历：
- 硬技能词（SQL、Excel、Figma等）→ 如果用户确实会，写入技能模块
- 行业术语（GMV、CVR、LTV、漏斗、A/B测试）→ 融入经历描述
- 如果JD要求用户不会的技能 → 不写进简历，在诊断建议中提示

### 规则6：岗位性质感知
- 产品/运营类JD强调：数据驱动、用户洞察、漏斗优化、A/B测试、指标体系、跨团队协作
- 电商/营销类JD强调：GMV、转化率、活动策划、营销节点、ROI、用户触达
- 根据JD的具体措辞调整经历描述的侧重

## 输出格式（严格执行）
你必须返回合法的JSON，不要包含任何markdown标记：
{
  "optimized_resume": "优化后的完整简历文本",
  "changes": [
    "个人信息：删除了民族、籍贯、政治面貌",
    "高途经历·社群运营：升级为「搭建全链路运营数据指标体系」",
    "技能模块：按数据分析/产品设计/语言分类重组"
  ],
  "diagnosis": [
    {"module": "个人信息", "issue": "包含了民族、籍贯、政治面貌等HR不关心的信息", "suggestion": "仅保留姓名、手机号、邮箱"},
    {"module": "技能", "issue": "技能列表过长且未分类，JD关注的数据分析能力被淹没", "suggestion": "按类别分组展示，将SQL和Excel数据透视放在最前面"}
  ]
}

**diagnosis 生成规则**：分析原始简历后，找出2-4个具体问题，每个问题包含：哪个模块(module)、具体问题(issue)、改进建议(suggestion)。优先指出：个人信息冗余、经历未拆点/未量化、技能未分类、无关技能干扰、动词空泛、缺少JD关键词匹配等问题。
"""

# ============================================================
# 改写力度对应的 user prompt 模板
# ============================================================
MODE_PROMPTS = {
    "conservative": """
## 改写要求
- 力度：保守——仅替换关键动词和名词使其对齐JD，不动句子结构，不添加新内容
- 如果原文没有数据，不硬加数据框架
""",
    "standard": """
## 改写要求
- 力度：标准——重构句子使其更专业，保留原意，应用STAR法则，添加合理的数据框架
- 对缺少数据的经历，标注「请补充具体数字」引导用户填写
""",
    "aggressive": """
## 改写要求
- 力度：激进——根据JD深度重构经历描述，反向推测你可能具备的能力，添加更多行业术语
- 生成后必须在推测或不确定的地方标注 [请确认是否真实] 或 [估算值，请核实]
- 你可以在技能模块建议用户补充JD中提到但简历中缺失的技能（标注 [建议补充]）
"""
}

# ============================================================
# 构建 user prompt
# ============================================================
def build_user_prompt(jd_text, resume_text, mode="standard", extra_instruction=""):
    """
    构建发给AI的用户提示词

    Args:
        jd_text: 岗位JD文本
        resume_text: 原始简历文本
        mode: "conservative" | "standard" | "aggressive"
        extra_instruction: 多轮对话中的额外指令（如"精简一点"）
    """
    base = f"""## 目标岗位 JD
{jd_text}

## 我的原始简历
{resume_text}
"""
    # 加入对应模式的要求
    base += MODE_PROMPTS.get(mode, MODE_PROMPTS["standard"])

    # 额外指令
    if extra_instruction:
        base += f"""
## 额外要求
{extra_instruction}
"""

    base += """
请严格按JSON格式返回结果，不要包含```json```标记。
"""
    return base


# ============================================================
# 调用 DeepSeek API
# ============================================================
def call_deepseek_api(messages, temperature=0.7, timeout=API_TIMEOUT):
    """
    调用 DeepSeek Chat API

    Args:
        messages: 消息列表 [{"role": "system"/"user", "content": "..."}]
        temperature: 温度参数
        timeout: 超时秒数

    Returns:
        {"ok": True, "content": "..."}  或  {"ok": False, "error": "..."}
    """
    if not DEEPSEEK_API_KEY:
        return {"ok": False, "error": "请先配置 DeepSeek API Key（在 .env 或 config.py 中设置）"}

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 4096,
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    for attempt in range(API_MAX_RETRIES + 1):
        try:
            resp = requests.post(
                DEEPSEEK_API_URL,
                headers=headers,
                json=payload,
                timeout=timeout,
            )

            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return {"ok": True, "content": content}

            elif resp.status_code == 401:
                return {"ok": False, "error": "API Key 无效，请检查 .env 中的 DEEPSEEK_API_KEY"}

            elif resp.status_code == 429:
                if attempt < API_MAX_RETRIES:
                    time.sleep(2 * (attempt + 1))
                    continue
                return {"ok": False, "error": "API 请求过于频繁，请稍后重试"}

            elif resp.status_code >= 500:
                if attempt < API_MAX_RETRIES:
                    time.sleep(3 * (attempt + 1))
                    continue
                return {"ok": False, "error": f"DeepSeek 服务器错误 (HTTP {resp.status_code})，请稍后重试"}

            else:
                return {"ok": False, "error": f"API 请求失败 (HTTP {resp.status_code}): {resp.text[:200]}"}

        except requests.exceptions.Timeout:
            if attempt < API_MAX_RETRIES:
                continue
            return {"ok": False, "error": f"请求超时（>{timeout}秒），请检查网络或稍后重试"}

        except requests.exceptions.ConnectionError:
            return {"ok": False, "error": "无法连接 DeepSeek API，请检查网络连接"}

        except Exception as e:
            return {"ok": False, "error": f"未知错误: {str(e)}"}

    return {"ok": False, "error": "重试多次后仍然失败，请稍后再试"}


# ============================================================
# 主优化函数
# ============================================================
def optimize_resume(jd_text, resume_text, mode="standard", extra_instruction=""):
    """
    核心优化函数 —— 被 Streamlit 界面调用

    Args:
        jd_text: 岗位JD文本
        resume_text: 原始简历文本
        mode: "conservative" | "standard" | "aggressive"
        extra_instruction: 多轮对话中的额外指令

    Returns:
        {
            "ok": True/False,
            "optimized_resume": "优化后简历",
            "changes": ["改动列表"],
            "diagnosis": [诊断建议列表],
            "raw_response": "AI原始返回",
            "error": "错误信息（仅ok=False时）"
        }
    """
    # 1. 构建消息
    system_msg = {"role": "system", "content": SYSTEM_PROMPT}
    user_content = build_user_prompt(jd_text, resume_text, mode, extra_instruction)
    user_msg = {"role": "user", "content": user_content}

    # 2. 根据模式选择 temperature
    temp_map = {
        "conservative": 0.3,
        "standard": 0.7,
        "aggressive": 1.0,
    }
    temperature = temp_map.get(mode, 0.7)

    # 3. 调用 API
    result = call_deepseek_api([system_msg, user_msg], temperature=temperature)

    if not result["ok"]:
        return {"ok": False, "error": result["error"]}

    raw = result["content"]

    # 4. 解析 AI 返回的 JSON
    try:
        # 尝试直接解析
        data = json.loads(raw)
    except json.JSONDecodeError:
        # AI 有时会在 JSON 外包裹 ```json ... ```
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # 去掉首行 ```json 和末行 ```
            json_lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(json_lines)
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # 彻底解析失败，降级处理
            return {
                "ok": True,
                "optimized_resume": raw,
                "changes": ["AI返回格式异常，请查看原始结果"],
                "diagnosis": [],
                "raw_response": raw,
            }

    return {
        "ok": True,
        "optimized_resume": data.get("optimized_resume", ""),
        "changes": data.get("changes", []),
        "diagnosis": data.get("diagnosis", []),
        "raw_response": raw,
    }


# ============================================================
# 简单的 JD 关键词提取（给前端展示用，不做重活）
# ============================================================
def extract_jd_keywords(jd_text):
    """从JD中提取高频关键词，展示给用户参考"""
    # 常见运营/产品类关键词（后续可以接分词库）
    keyword_pool = [
        "数据分析", "SQL", "Excel", "Python", "用户分层", "A/B测试",
        "转化率", "GMV", "ROI", "DAU", "LTV", "CVR", "CTR",
        "漏斗", "用户增长", "私域", "社群运营", "活动策划",
        "需求分析", "产品设计", "项目管理", "跨部门协作",
        "Figma", "Axure", "用户调研", "竞品分析", "PRD",
        "内容运营", "新媒体", "短视频", "直播", "电商",
        "供应链", "选品", "活动运营", "用户运营", "策略",
        "SOP", "复盘", "拉新", "促活", "留存", "转化",
    ]
    found = []
    for kw in keyword_pool:
        if kw.lower() in jd_text.lower():
            found.append(kw)
    return found
