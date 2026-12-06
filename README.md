# bill-clue-eval（台阶 1：离线线索分类评测台）

基于 `bill-review` 的真实线索契约（`advisory.py` / `short_labels.py`），亲手实现最小分类器、严格边界校验和量化评测脚本，用于指导 `bill-review/SKILL.md` 的提示词与线索策略优化。

## 1. 真实输入/输出契约（对齐 `bill-review`）

### 输入（来自 `report.py --list-clues [--cloud-short]`）

```json
{
  "clues": [
    "咖啡",
    "对手信息：药店；交易摘要：药房",
    "短文本：商户：瑞幸咖啡；商品：生椰拿铁"
  ],
  "allowed_categories": [
    "餐饮美食", "日用百货", "交通出行", "服饰装扮",
    "数码电器", "家居家装", "运动户外", "美容美妆",
    "文化休闲", "教育培训", "生活服务", "医疗健康",
    "宠物生活", "酒店旅游", "通信缴费", "生活缴费"
  ]
}
```

### 输出（传给 `report.py --suggestions-json`）

```json
{
  "咖啡": "餐饮美食",
  "对手信息：药店；交易摘要：药房": "医疗健康",
  "短文本：商户：瑞幸咖啡；商品：生椰拿铁": "餐饮美食"
}
```

### 必须守住的 3 条硬边界（`bill-review` 侧会直接报错拒绝违反项）

1. **键完全一致**：返回的每一个 key 必须**一字不差**出现在输入 `clues` 中（不能简写，不能把全角 `：` / `；` 改成半角）。
2. **值严格闭集**：返回的每一个 value 必须是 16 个 `allowed_categories` 之一（不能输出 `"餐饮"`、`"其他"`、`"未知"` 或 `null`）。
3. **不确定就弃答**：信息不足或存在跨品类冲突的线索，**从最终结果字典里省略该 key**（不要硬猜）；异常/超时时安全降级为 `{}`。

## 2. 环境准备（Windows PowerShell）

```powershell
cd D:\python_work\bill-clue-eval
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# 编辑 .env，填入你的 DEEPSEEK_API_KEY
```

## 3. 本人亲手实现的三块核心代码

1. **`src/validator.py`（先写这个，纯确定性逻辑，零 API 成本）**
   - 写一个 `sanitize_suggestions(raw_output, input_clues, allowed_categories) -> tuple[dict[str, str], list[dict]]`：
     - 过滤/记录所有非法 key（不在 `input_clues` 里）、非法 value（不在 `allowed_categories` 里或非字符串）、显式 `null`（视作弃答）；
     - 保证返回值**一定能安全喂给 `bill-review --suggestions-json`**，绝不抛出未捕获异常导致整份账单报告失败。
   - 配 `tests/test_validator.py`：至少覆盖 5 个边界（合法输出、半角冒号改写 key、编造类别名、显式 null 弃答、坏 JSON/非字典输入）。

2. **`src/classifier.py`（调 DeepSeek API）**
   - 用 `openai` SDK 连接 DeepSeek（`base_url="https://api.deepseek.com"`，`model="deepseek-chat"`）；
   - 开启 JSON Mode（`response_format={"type": "json_object"}`）并设计清晰的 System Prompt + Schema 约定；
   - 接入 `validator.py` 完成校验与超时/网络异常安全降级。

3. **`src/eval.py`（跑 28 条脱敏评测集 `data/eval_cases.jsonl`）**
   - 输出 4 个核心指标：
     - **Coverage（覆盖率）**：应该分类的样本里给出了建议的比例；
     - **Precision（建议准确率）**：所有给出建议的样本里答对的比例；
     - **Hallucination / Guessing Rate（乱猜率）**：`expected=null`（应弃答）的样本里却给出了分类的比例；
     - **Schema Violation Count（契约违规数）**：模型原始输出里被 `validator` 拦掉的非法 key/value 次数。
   - 跑两次对照（例如 v1 朴素 Prompt vs v2 强弃答+防改写 Prompt），把结果记回 Obsidian 实验卡。
