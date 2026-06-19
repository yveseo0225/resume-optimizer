# Resume Optimizer — Project Context

## Tech Stack (Final)
- **Interface**: Streamlit (Python web framework, no HTML/CSS/JS needed)
- **AI API**: DeepSeek Chat API (user already purchased, compatible with OpenAI format)
- **Word export**: python-docx
- **File parsing**: python-docx (Word), pdfplumber (PDF text-based only, NO OCR)
- **Deployment**: Streamlit Cloud (free)
- **Storage (future)**: JSON files / SQLite

## Key PRD Decisions
- **Product**: Web app, not desktop or CLI — suitable for portfolio sharing
- **Target users**: ALL job seekers (not limited to product/ecommerce ops; those are seed users)
- **Input methods**: File upload (.docx/.pdf/.txt) + text paste; NO image/OCR support
- **Rewrite mode**: Default "standard" (reframe + quantify + STAR), user can switch to "aggressive" (guess + annotate)
- **Data quantification**: Add reasonable data framework, mark [estimate, please verify] — NEVER fabricate
- **Resume format**: Bullet points with "Subtitle: Content" structure, 1-3 lines each
- **Output**: Left-right comparison view, Word export, multi-turn chat refinement
- **Privacy**: Personal info untouched, AI never sees unmasked data (keep as-is)
- **Language**: Chinese primarily, English keywords mixed in (SQL, ROI, DAU) accepted

## User's Resume Patterns (from real examples)
- Education: XX大学 (211) 工商管理 硕士; XX学院 市场营销 本科
- 3 work experiences: XX在线教育公司(用户运营), XX汽车社区公司(用户增长), XX省级电视台(新媒体运营)
- Has original version + two targeted versions (产品运营, 电商运营)
- Key optimization moves observed: verb upgrade, bullet splitting, data reframing, module reordering

## P0 vs P1
- P0 (Day 1): JD input + resume input (both with file upload), AI optimize, left-right compare, Word export, AI diagnosis, multi-turn chat, 3 intensity modes, quick command buttons
- P1 (Week 2-3): Resume library, optimization history, match score, sentence-level diff, user login
- Explicitly NOT doing: OCR/image recognition, mobile optimization

## User's Quick Commands
1. "太夸张了，保守一点"
2. "精简一点，去掉空话套话"
3. "这段实习帮我再拔高一点"