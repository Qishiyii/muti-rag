#!/usr/bin/env python3
"""
LangExtract + DeepSeek MVP 测试

流程：读取文本输入 → LangExtract 解析 → 结果生成
"""

import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

# =============================================================================
# 配置加载
# =============================================================================

def load_config():
    """从 .env 文件加载配置"""
    load_dotenv()

    config = {
        "api_key": os.getenv("DEEPSEEK_API_KEY"),
        "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        "model_id": os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat"),
    }

    if not config["api_key"]:
        raise ValueError("DEEPSEEK_API_KEY is required in .env file")

    print("=" * 60)
    print("LangExtract + DeepSeek MVP 配置加载完成")
    print("=" * 60)
    for key, value in config.items():
        if key == "api_key":
            print(f"  {key}: {value[:15]}...{value[-5:]}")
        else:
            print(f"  {key}: {value}")
    print("=" * 60)

    return config


# =============================================================================
# 模拟数据
# =============================================================================

SIMULATED_TEXT = """
Apple Inc. was founded by Steve Jobs, Steve Wozniak, and Ronald Wayne in Cupertino, California in 1976.
The company went public in 1980 and later introduced the Macintosh in 1984.
Tim Cook became CEO in 2011 after Steve Jobs passed away.
Apple's headquarters is located in Cupertino, California.
Microsoft Corporation was founded by Bill Gates and Paul Allen in Albuquerque, New Mexico in 1975.
Bill Gates served as CEO of Microsoft until 2000.
Today, Microsoft is led by Satya Nadella as CEO.
Google was founded by Larry Page and Sergey Brin while they were PhD students at Stanford University in 1998.
The company went public in 2004 and is headquartered in Mountain View, California.
"""

# =============================================================================
# Step 1: 准备 ExampleData
# =============================================================================

def prepare_examples():
    """准备少样本示例"""
    print("\n[Step 1] 准备少样本示例")

    from langextract.core.data import ExampleData, Extraction

    examples = [
        ExampleData(
            text="Tesla was founded by Elon Musk in Austin, Texas in 2003.",
            extractions=[
                Extraction(
                    extraction_class="COMPANY",
                    extraction_text="Tesla",
                ),
                Extraction(
                    extraction_class="PERSON",
                    extraction_text="Elon Musk",
                ),
                Extraction(
                    extraction_class="LOCATION",
                    extraction_text="Austin, Texas",
                ),
                Extraction(
                    extraction_class="YEAR",
                    extraction_text="2003",
                ),
            ]
        )
    ]

    print(f"  示例数量: {len(examples)}")
    print(f"  示例文本: {examples[0].text[:50]}...")
    print(f"  预期抽取: {[e.extraction_class for e in examples[0].extractions]}")

    return examples


# =============================================================================
# Step 2: 配置模型并执行抽取
# =============================================================================

def run_extraction(text: str, examples, config: dict):
    """执行 LangExtract 抽取"""
    print("\n[Step 2] 配置 LangExtract + DeepSeek")

    from langextract import extract
    from langextract.factory import ModelConfig, create_model

    # 方式：通过 ModelConfig 显式指定 OpenAI Provider + DeepSeek
    model_config = ModelConfig(
        model_id=config["model_id"],
        provider="openai",
        provider_kwargs={
            "api_key": config["api_key"],
            "base_url": config["base_url"],
            "temperature": 0.0,
        }
    )

    print(f"  Provider: OpenAI")
    print(f"  Model ID: {config['model_id']}")
    print(f"  Base URL: {config['base_url']}")
    print(f"  Temperature: 0.0")

    # 创建模型
    print("\n  正在创建模型...")
    model = create_model(model_config)
    print(f"  ✅ 模型创建成功!")

    # 执行抽取
    print(f"\n[Step 3] 执行信息抽取")
    print(f"  输入文本长度: {len(text)} 字符")

    result = extract(
        text_or_documents=text,
        prompt_description="Extract company names, founders, locations, and founding years. Also extract any CEO or leadership information.",
        examples=examples,
        model=model,
        max_char_buffer=500,
        temperature=0.0,
        use_schema_constraints=True,
        show_progress=True,
    )

    print(f"  ✅ 抽取完成!")
    return result


# =============================================================================
# Step 4: 展示结果
# =============================================================================

def display_results(result):
    """展示抽取结果"""
    print("\n[Step 4] 抽取结果")

    print(f"\n  文档 ID: {result.document_id}")
    print(f"  抽取数量: {len(result.extractions)} 个实体")

    # 按类型分组
    by_class = {}
    for ext in result.extractions:
        cls = ext.extraction_class
        if cls not in by_class:
            by_class[cls] = []
        by_class[cls].append(ext)

    print(f"\n  实体类型分布:")
    for cls, extractions in by_class.items():
        print(f"    {cls}: {len(extractions)} 个")

    print(f"\n  详细结果:")
    for i, ext in enumerate(result.extractions, 1):
        print(f"\n    [{i}] {ext.extraction_class}")
        print(f"        文本: {ext.extraction_text}")
        if ext.char_interval:
            print(f"        位置: [{ext.char_interval.start_pos}, {ext.char_interval.end_pos})")
        if ext.alignment_status:
            print(f"        对齐状态: {ext.alignment_status.value}")
        if ext.attributes:
            print(f"        属性: {ext.attributes}")

    return result


# =============================================================================
# Step 5: 保存结果
# =============================================================================

def save_results(result, output_dir: str = "./output"):
    """保存结果到 JSONL"""
    print(f"\n[Step 5] 保存结果")

    from langextract.io import save_annotated_documents

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / "deepseek_extractions.jsonl"

    # 转换为可序列化格式
    def gen():
        yield result

    save_annotated_documents(
        annotated_documents=gen(),
        output_dir=output_path,
        output_name="deepseek_extractions.jsonl",
        show_progress=False,
    )

    print(f"  ✅ 结果已保存到: {output_file}")

    # 读取并显示保存的内容
    content = output_file.read_text(encoding="utf-8")
    print(f"\n  JSONL 内容预览:")
    print(f"  {content[:500]}...")

    return output_file


# =============================================================================
# 主流程
# =============================================================================

def main():
    """MVP 主流程"""
    print("=" * 60)
    print("LangExtract + DeepSeek MVP 测试")
    print("=" * 60)

    # 加载配置
    config = load_config()

    # 准备示例
    examples = prepare_examples()

    # 模拟文本输入
    print(f"\n[数据] 模拟文本输入")
    print(f"  长度: {len(SIMULATED_TEXT)} 字符")
    print(f"  内容预览: {SIMULATED_TEXT[:100]}...")

    try:
        # 执行抽取
        result = run_extraction(SIMULATED_TEXT, examples, config)

        # 展示结果
        display_results(result)

        # 保存结果
        output_file = save_results(result)

        print("\n" + "=" * 60)
        print("✅ MVP 测试完成!")
        print(f"结果保存在: {output_file}")
        print("=" * 60)

        return result

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
