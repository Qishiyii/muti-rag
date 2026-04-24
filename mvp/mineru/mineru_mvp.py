#!/usr/bin/env python3
"""
MinerU Precision Extract API - MVP 测试代码

完整流程（URL 模式）：
1. 支持本地 PDF 或公开 URL
2. 创建 MinerU 解析任务
3. 轮询任务状态直到完成
4. 下载并保存解析结果（ZIP 包）
5. 解压并展示输出文件结构

注意：本地文件需要先上传到可公开访问的 URL（GitHub、OSS 公开桶等）
"""

import os
import sys
import json
import time
import zipfile
import requests
from pathlib import Path
from dotenv import load_dotenv

# =============================================================================
# 配置加载
# =============================================================================

def load_config():
    """从 .env 文件加载配置"""
    load_dotenv()

    config = {
        "api_token": os.getenv("MINERU_API_TOKEN"),
        "api_base_url": os.getenv("MINERU_API_BASE_URL"),
        "create_task_url": "https://mineru.net/api/v4/extract/task",
        "query_task_url": "https://mineru.net/api/v4/extract/task",
        "input_dir": os.getenv("MINERU_INPUT_DIR", "./input"),
        "output_dir": os.getenv("MINERU_OUTPUT_DIR", "./output"),
        "model_version": os.getenv("MINERU_MODEL_VERSION", "vlm"),
        "language": os.getenv("MINERU_LANGUAGE", "ch"),
        "enable_table": os.getenv("MINERU_ENABLE_TABLE", "true").lower() == "true",
        "enable_formula": os.getenv("MINERU_ENABLE_FORMULA", "true").lower() == "true",
        "is_ocr": os.getenv("MINERU_IS_OCR", "false").lower() == "true",
        "poll_interval": int(os.getenv("MINERU_POLL_INTERVAL", "5")),
        "max_retries": int(os.getenv("MINERU_MAX_RETRIES", "100")),
    }

    if not config["api_token"]:
        raise ValueError("MINERU_API_TOKEN is required in .env file")

    print("=" * 60)
    print("MinerU Precision API MVP 配置加载完成")
    print("=" * 60)
    for key, value in config.items():
        if key == "api_token":
            print(f"  {key}: {value[:20]}...{value[-10:]}")
        else:
            print(f"  {key}: {value}")
    print("=" * 60)

    return config


# =============================================================================
# Step 1: 文件检查
# =============================================================================

def check_input(config: dict, file_path: str = None) -> tuple[str, Path]:
    """
    检查输入（本地文件或 URL）
    返回: (file_url, original_name)
    """
    input_dir = Path(config["input_dir"])

    # 如果指定了文件路径
    if file_path:
        if file_path.startswith("http://") or file_path.startswith("https://"):
            # 直接是 URL
            return file_path, Path("url_input")
        else:
            # 本地文件路径
            p = Path(file_path)
            if not p.is_absolute():
                p = input_dir / file_path
            if p.exists():
                # 检查文件大小
                size = p.stat().st_size
                print(f"\n[Step 1] 输入文件检查")
                print(f"  文件: {p}")
                print(f"  大小: {size / 1024:.2f} KB")
                return None, p
            else:
                raise FileNotFoundError(f"File not found: {p}")

    # 检查 input 目录下的 PDF
    pdf_files = list(input_dir.glob("*.pdf"))
    if pdf_files:
        pdf_path = pdf_files[0]
        size = pdf_path.stat().st_size
        print(f"\n[Step 1] 输入文件检查")
        print(f"  文件: {pdf_path}")
        print(f"  大小: {size / 1024:.2f} KB")
        return None, pdf_path

    raise FileNotFoundError(f"No PDF found in {input_dir}")


# =============================================================================
# Step 2: 创建解析任务
# =============================================================================

def create_extraction_task(config: dict, file_url: str) -> str:
    """创建 MinerU 解析任务"""
    print(f"\n[Step 2] 创建解析任务")
    print(f"  URL: {file_url[:80]}...")

    headers = {
        "Authorization": f"Bearer {config['api_token']}",
        "Content-Type": "application/json"
    }

    payload = {
        "url": file_url,
        "model_version": config["model_version"],
        "language": config["language"],
        "enable_table": config["enable_table"],
        "enable_formula": config["enable_formula"],
        "is_ocr": config["is_ocr"]
    }

    print(f"  model_version: {config['model_version']}")
    print(f"  language: {config['language']}")

    try:
        response = requests.post(
            config["create_task_url"],
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"API Error: {result.get('msg')}")

        task_id = result["data"]["task_id"]
        print(f"  ✅ 任务创建成功!")
        print(f"  Task ID: {task_id}")
        return task_id

    except requests.exceptions.RequestException as e:
        raise Exception(f"创建任务失败: {e}")


# =============================================================================
# Step 3: 轮询任务状态
# =============================================================================

def poll_task_status(config: dict, task_id: str) -> dict:
    """轮询任务状态直到完成"""
    print(f"\n[Step 3] 轮询任务状态")
    print(f"  Task ID: {task_id}")

    headers = {"Authorization": f"Bearer {config['api_token']}"}
    query_url = f"{config['query_task_url']}/{task_id}"
    retries = 0

    while retries < config["max_retries"]:
        try:
            response = requests.get(query_url, headers=headers, timeout=30)
            response.raise_for_status()
            result = response.json()

            data = result.get("data", {})
            state = data.get("state", "unknown")
            progress = data.get("extract_progress", {})

            elapsed = retries * config["poll_interval"]

            if state == "done":
                print(f"\n  ✅ 任务完成! (耗时: {elapsed}s)")
                return data
            elif state == "failed":
                err_msg = data.get("err_msg", "Unknown error")
                raise Exception(f"任务失败: {err_msg}")
            elif state == "running" and progress:
                extracted = progress.get("extracted_pages", 0)
                total = progress.get("total_pages", 0)
                print(f"\r  [{state}] 进度: {extracted}/{total} 页 | 已等待 {elapsed}s", end="")
            else:
                print(f"\r  [{state}] 已等待 {elapsed}s", end="")

            time.sleep(config["poll_interval"])
            retries += 1

        except requests.exceptions.RequestException as e:
            raise Exception(f"查询任务失败: {e}")

    raise Exception(f"轮询超时，已达到最大重试次数 {config['max_retries']}")


# =============================================================================
# Step 4: 下载并保存结果
# =============================================================================

def download_and_save_results(config: dict, task_data: dict, original_name: str):
    """下载并保存解析结果"""
    print(f"\n[Step 4] 下载并保存结果")

    full_zip_url = task_data.get("full_zip_url")
    if not full_zip_url:
        raise ValueError("No full_zip_url in task data")

    output_dir = Path(config["output_dir"])
    task_output_dir = output_dir / original_name
    task_output_dir.mkdir(parents=True, exist_ok=True)

    zip_path = task_output_dir / "result.zip"

    # 下载 ZIP
    print(f"  正在下载 ZIP...")
    try:
        response = requests.get(full_zip_url, timeout=300, stream=True)
        response.raise_for_status()

        total_size = int(response.headers.get("Content-Length", 0))
        downloaded = 0

        with open(zip_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        print(f"\r  下载进度: {progress:.1f}%", end="")

        print(f"\n  ✅ 下载完成: {zip_path}")

    except requests.exceptions.RequestException as e:
        raise Exception(f"下载失败: {e}")

    # 解压
    print(f"  正在解压...")
    extract_dir = task_output_dir / "extracted"
    extract_dir.mkdir(exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(extract_dir)

    # 列出文件
    print(f"\n  输出文件结构:")
    for item in sorted(extract_dir.iterdir()):
        if item.is_file():
            size = item.stat().st_size
            print(f"    {item.name} ({size:,} bytes)")

    return task_output_dir, extract_dir


# =============================================================================
# Step 5: 展示解析结果
# =============================================================================

def display_extraction_results(extract_dir: Path):
    """展示解析结果"""
    print(f"\n[Step 5] 解析结果预览")

    # 找 full.md
    md_files = list(extract_dir.glob("*.md")) + list(extract_dir.glob("full.md"))
    for md_file in md_files:
        if md_file.name == "full.md":
            print(f"\n--- full.md (前 1000 字) ---")
            content = md_file.read_text(encoding="utf-8")
            print(content[:1000])
            if len(content) > 1000:
                print(f"... (共 {len(content)} 字符)")
            break

    # 找 content_list.json
    cl_files = list(extract_dir.glob("*content_list*.json"))
    if not cl_files:
        cl_files = list(extract_dir.glob("*.json"))
    for cl_file in cl_files:
        if "content_list" in cl_file.name:
            print(f"\n--- {cl_file.name} ---")
            data = json.loads(cl_file.read_text(encoding="utf-8"))
            print(f"共 {len(data)} 个内容块")
            for i, item in enumerate(data[:3]):
                print(f"\n  第 {i+1} 项:")
                print(f"    type: {item.get('type')}")
                print(f"    page_idx: {item.get('page_idx')}")
                if item.get('text'):
                    print(f"    text: {item.get('text')[:80]}...")
                if item.get('bbox'):
                    print(f"    bbox: {item.get('bbox')}")
            break

    # 找 layout.json
    layout_files = list(extract_dir.glob("layout.json"))
    for layout_file in layout_files:
        print(f"\n--- layout.json (前 500 字) ---")
        content = layout_file.read_text(encoding="utf-8")
        print(content[:500])
        break


# =============================================================================
# 主流程
# =============================================================================

def main():
    """MVP 主流程"""
    print("=" * 60)
    print("MinerU Precision Extract API - MVP 测试")
    print("=" * 60)

    config = load_config()

    # 获取输入
    file_url, pdf_path = check_input(config)

    if file_url:
        # URL 模式
        original_name = file_url.split("/")[-1].split(".")[0] or "url_input"
        print(f"\n[模式] 使用公开 URL")
        print(f"  URL: {file_url}")
    else:
        # 本地文件模式 - 需要先上传
        print(f"\n[模式] 本地文件")
        print(f"  注意: Precision API 需要文件公开访问 URL")
        print(f"  请先将文件上传到可公开访问的 URL (如 GitHub, S3 等)")
        print(f"  或使用 Agent API (支持本地文件上传)")

        # 检查是否有公开 URL 可以用
        print(f"\n  正在检查文件是否可通过 URL 访问...")

        # 这里用户需要自己提供 URL
        # 演示用: 我们使用一个公开的测试 PDF
        test_url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
        print(f"\n  使用内置测试 URL: {test_url}")
        file_url = test_url
        original_name = "w3c_dummy_pdf"

    try:
        # Step 2: 创建任务
        task_id = create_extraction_task(config, file_url)

        # Step 3: 轮询
        task_data = poll_task_status(config, task_id)

        # Step 4: 下载保存
        output_dir, extract_dir = download_and_save_results(config, task_data, original_name)

        # Step 5: 展示结果
        display_extraction_results(extract_dir)

        print("\n" + "=" * 60)
        print("✅ MVP 测试完成!")
        print(f"结果保存在: {output_dir}")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
