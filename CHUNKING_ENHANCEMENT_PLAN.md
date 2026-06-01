# 教材类 PDF 分块增强计划

本文记录当前项目分块策略的现状、局限，以及面向教材类 PDF 的增强方向。

## 1. 当前实现概览

当前 Ingestion 流程为：

```text
PDF -> PdfLoader -> Document -> DocumentChunker -> RecursiveSplitter -> Transform -> Embedding -> Upsert
```

关键实现位置：

- `src/libs/loader/pdf_loader.py`
- `src/ingestion/chunking/document_chunker.py`
- `src/libs/splitter/recursive_splitter.py`
- `config/settings.yaml`

当前配置：

```yaml
ingestion:
  chunk_size: 1000
  chunk_overlap: 200
  splitter: "recursive"
```

当前分块器基于 LangChain `RecursiveCharacterTextSplitter`，按以下分隔符递归切分：

```python
[
    "\n\n",
    "\n",
    ". ",
    "! ",
    "? ",
    "; ",
    ", ",
    " ",
    "",
]
```

切分顺序可以理解为：段落、行、句子、短语、单词、字符。系统会尽量让每个 chunk 不超过 1000 个字符，并保留 200 个字符重叠。

## 2. 当前策略的性质

当前策略是“PDF 转 Markdown 后的递归字符分块”，不是严格意义上的语义分块。

主要特点：

1. 按字符长度切分，不按 token 长度切分。
2. 使用段落、换行、标点等规则尽量保留自然边界。
3. 没有使用 embedding 相似度来判断语义断点。
4. 没有使用 Markdown 标题层级专用切分器。
5. `DocumentChunker` 会给每个 chunk 生成稳定 ID，并继承文档 metadata。
6. 图片通过 `[IMAGE: image_id]` 占位符和 `image_refs` 与 chunk 关联。

## 3. 对教材类 PDF 的适配问题

当前策略可以作为普通文档 RAG 的 baseline，但对教材类 PDF 还不够理想。

教材类 PDF 常见特点：

- 章节层级清晰。
- 定义、定理、证明、例题、习题之间存在强结构关系。
- 公式、表格、图示较多。
- 内容经常跨页。
- 用户查询经常需要精确页码和章节定位。

当前短板：

1. 缺少 page-aware chunking，chunk 通常不知道自己来自第几页。
2. 缺少 chapter、section、heading path 等层级 metadata。
3. 不识别定义、定理、证明、例题、习题、表格、公式等教材语义单元。
4. 图片占位符目前追加到文本末尾，不能保证和原始上下文位置一致。
5. `chunk_size=1000` 字符可能切断完整知识单元，尤其是定义加解释加例题这种结构。
6. 仅靠 overlap 不能稳定解决上下文断裂问题。

## 4. 增强目标

目标是把当前“通用递归分块”升级为“教材结构感知分块”。

增强后的系统应满足：

1. 保留页码、章节、标题路径等定位信息。
2. 尽量不切断定义、定理、证明、例题、习题等完整语义单元。
3. 让图片、表格、公式与其上下文稳定绑定。
4. 支持小 chunk 精准召回，同时支持大上下文回答。
5. 支持基于数据评估分块质量，而不是凭感觉调参。

## 5. 推荐增强路线

### 阶段一：改进 PDF Loader

优先让 PDF 解析输出更可靠的结构信息。

建议改造：

1. 按页解析 PDF，保留 `page_num`。
2. 输出 page-level text blocks，而不是只输出整篇文本。
3. 图片、表格、公式占位符应尽量插入原始位置。
4. 为图片 metadata 补充页码、坐标、附近文本。
5. 对扫描版 PDF 增加 OCR 接口预留。

可考虑的解析方案：

- PyMuPDF layout extraction
- Docling
- Unstructured
- LlamaParse
- Marker

验收标准：

1. 每个 chunk 至少能追溯到 `page_start` 和 `page_end`。
2. 图片占位符不再统一堆到文档末尾。
3. 图文相邻关系在解析结果中可验证。

### 阶段二：增加结构感知分块器

新增一个 splitter，例如：

```text
src/libs/splitter/section_aware_splitter.py
```

核心逻辑：

1. 先识别章节标题和标题路径。
2. 在 section 内部再做递归切分。
3. 切分时优先保护以下结构：
   - 定义
   - 定理
   - 证明
   - 例题
   - 习题
   - 表格
   - 图注
   - 公式块
4. 超长 section 再使用 recursive splitter 兜底。

每个 chunk metadata 建议增加：

```json
{
  "page_start": 12,
  "page_end": 14,
  "chapter": "第 3 章",
  "section_path": ["第 3 章", "3.2 信息增益"],
  "heading": "3.2 信息增益",
  "chunk_type": "definition|theorem|proof|example|exercise|normal",
  "parent_section_id": "..."
}
```

验收标准：

1. 同一章节下的 chunk 都带有一致的 `section_path`。
2. 定义、例题、证明等结构不会被无意义切断。
3. 超长内容仍能稳定切分，不会产生过大 chunk。

### 阶段三：引入 parent-child chunk

教材类文档建议采用双层 chunk：

```text
child chunk: 用于精准召回，较短
parent chunk: 用于回答生成，保留更完整上下文
```

建议尺寸：

- child chunk: 300 到 800 tokens
- parent chunk: 1500 到 4000 tokens，或一个完整 section

查询流程：

```text
query -> 检索 child chunks -> 映射到 parent section -> 使用 parent context 生成回答
```

优点：

1. 召回更精准。
2. 回答上下文更完整。
3. 能减少“命中了半个定义”或“只命中证明中间一段”的问题。

验收标准：

1. 检索结果能返回 child chunk 和 parent chunk 的映射关系。
2. 回答构建阶段可以使用 parent context。
3. citation 仍能精确指向页码和原始 chunk。

### 阶段四：将标题路径注入 chunk text

为提高 embedding 的上下文感知，建议在向量化前给 chunk text 增加轻量上下文前缀。

示例：

```text
教材：机器学习
章节：第 4 章 决策树 / 4.2 信息增益
页码：第 76 到 78 页

正文内容...
```

注意：

1. 前缀应参与 embedding。
2. 原文正文仍应保留，不能只存增强后的文本。
3. metadata 中也应保留结构化字段，便于过滤和 citation。

验收标准：

1. 同一概念在不同章节中更容易被区分。
2. 查询章节相关问题时，召回结果更稳定。
3. 返回给用户时可以选择展示原文，不展示内部前缀。

### 阶段五：建立分块质量评估集

需要用数据判断分块策略是否真的变好。

建议增加教材类 golden set：

```json
{
  "query": "信息增益是什么？",
  "expected_chunk_ids": ["..."],
  "expected_pages": [76, 77],
  "expected_section_path": ["第 4 章", "4.2 信息增益"]
}
```

建议指标：

1. Hit@K
2. MRR
3. expected page 命中率
4. expected section 命中率
5. chunk 完整性人工评分
6. 图文关联命中率

验收标准：

1. 修改 chunk size、splitter 或 parser 后，可以量化对召回质量的影响。
2. 每次策略调整都能跑回归测试。
3. 评估报告能区分“召回失败”和“分块边界失败”。

## 6. 推荐优先级

建议按以下顺序实施：

1. PDF Loader page-aware 改造。
2. 修复图片占位符位置问题。
3. 增加 section-aware splitter。
4. 增加 heading path 和 page metadata。
5. 引入 parent-child chunk。
6. 建立教材类 golden test set。
7. 再考虑 embedding-based semantic splitter。

原因：

- 教材 PDF 的首要问题通常不是 embedding 不够强，而是解析和结构丢失。
- 如果页码、章节、图文位置在 Loader 阶段已经丢失，后面的语义分块很难补回来。
- 先保证结构信息正确，再做语义切分和检索优化，收益更稳定。

## 7. 结论

当前项目的分块策略适合做通用文档 RAG 的 baseline，但对教材类 PDF 还需要增强。下一步重点不应直接切换到复杂的 semantic splitter，而应先补齐 PDF 结构解析、页码定位、章节路径、图文位置和 parent-child chunk 能力。

推荐方向是：

```text
Page-aware PDF parsing -> Section-aware chunking -> Parent-child retrieval -> Data-driven evaluation
```
