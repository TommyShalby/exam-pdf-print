# exam-pdf-print

`exam-pdf-print` 是一个用于批量处理考试 / 真题 PDF 的小工具。

它不做广告、水印、二维码清理；它只做一件事：**从 PDF 前半部分提取题目页，并生成更适合 A4 打印的紧凑版本**。

## 适合什么场景

- 一批 PDF 里前几页是题目，后面是答案或解析。
- 你只想打印题目部分。
- 你想把题目页压缩成更省纸的 A4 打印版。
- 你不想手动一个个打开 PDF、裁边、另存。

## 功能模式

| 模式 | 说明 | 是否缩放 | 省纸效果 |
|---|---|---:|---:|
| `question-only` | 只保留题目页，页面原样复制 | 否 | 低 |
| `compact` | 裁掉内容周围空白，再适配到 A4 | 可能 | 中 |
| `2up` | 两页题目上下排到一张 A4 | 是 | 高 |
| `noscale-trim` | 裁白边并尽量保持原尺寸，不主动缩放 | 否 | 中低 |

默认模式是 `2up`，因为它最直接省纸。

## 安装

建议先建一个虚拟环境：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

## 使用

处理一个目录里的所有 PDF：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode 2up
```

处理单个 PDF：

```bash
exam-pdf-print make input.pdf output.pdf --mode compact
```

只提取题目页：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode question-only
```

不主动缩放，只做原尺寸裁白边：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode noscale-trim
```

指定保留前几页为题目页：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode 2up --question-pages 8
```

调整页边距：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode compact --margin-mm 10
```

## 题目页判断规则

如果不传 `--question-pages`，程序会按总页数粗略判断前几页是题目：

| PDF 总页数 | 默认保留题目页 |
|---:|---:|
| <= 11 | 最多 5 页 |
| <= 15 | 6 页 |
| <= 20 | 7 页 |
| > 20 | 8 页 |

这不是智能识别答案开始页，只是一个保守规则。更准确的做法是手动传：

```bash
exam-pdf-print make input_pdfs output_pdfs --question-pages 7
```

## 推荐工作流

```bash
mkdir input_pdfs output_pdfs
# 把要处理的 PDF 放进 input_pdfs
exam-pdf-print make input_pdfs output_pdfs --mode 2up
```

如果打印后发现字太小，换成：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode compact
```

如果你特别在意原字号，换成：

```bash
exam-pdf-print make input_pdfs output_pdfs --mode noscale-trim
```

## 项目结构

```text
exam-pdf-print/
├── src/exam_pdf_print/
│   ├── cli.py             # 命令行入口
│   ├── layouts.py         # 四种输出模式
│   ├── geometry.py        # PDF 内容区域检测
│   ├── question_pages.py  # 题目页数量规则
│   └── constants.py       # A4 尺寸、单位换算
├── tests/
└── legacy/
```

## 注意事项

- 请只处理你有权使用的 PDF。
- 本项目不会删除广告、水印或二维码。
- `2up` 会缩小页面内容，打印前建议先抽查一份效果。
- `noscale-trim` 不主动缩放。如果某页内容本身已经超过 A4 可打印范围，程序会保留原页，避免误裁题目。

## 开发

运行测试：

```bash
pip install -e . pytest
pytest
```

本项目的核心依赖是 [PyMuPDF](https://pymupdf.readthedocs.io/)。
