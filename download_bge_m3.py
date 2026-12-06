"""
下载 BAAI/bge-m3 模型到 ./bge-m3 目录
使用 hf-mirror.com 镜像源（国内可访问）
"""
import os
import sys

os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from huggingface_hub import snapshot_download

MODEL_ID = "BAAI/bge-m3"
LOCAL_DIR = "./bge-m3"

def main():
    print("=" * 60)
    print("下载 BAAI/bge-m3 模型")
    print("=" * 60)
    print(f"模型ID: {MODEL_ID}")
    print(f"本地目录: {LOCAL_DIR}")
    print(f"镜像源: {os.environ.get('HF_ENDPOINT', 'https://huggingface.co')}")
    print()

    if not os.path.exists(LOCAL_DIR):
        os.makedirs(LOCAL_DIR)

    try:
        print("[1/2] 开始下载模型文件...")
        print("      (模型约2.3GB，请耐心等待)")
        print()

        snapshot_download(
            repo_id=MODEL_ID,
            local_dir=LOCAL_DIR,
            local_dir_use_symlinks=False,
            resume_download=True,
            allow_patterns=[
                "*.json",
                "*.txt",
                "*.bin",
                "*.safetensors",
                "*.pt",
                "tokenizer*",
                "vocab*",
                "sentencepiece*",
                "special_tokens*",
            ],
        )

        print()
        print("[2/2] 验证下载文件...")
        required_files = [
            "config.json",
            "tokenizer_config.json",
        ]

        weight_files = ["pytorch_model.bin", "model.safetensors"]
        tokenizer_files = ["tokenizer.json", "vocab.txt", "sentencepiece.bpe.model"]

        found_weight = any(os.path.exists(os.path.join(LOCAL_DIR, f)) for f in weight_files)
        found_tokenizer = any(os.path.exists(os.path.join(LOCAL_DIR, f)) for f in tokenizer_files)

        print(f"  config.json: {'OK' if os.path.exists(os.path.join(LOCAL_DIR, 'config.json')) else 'MISSING'}")
        print(f"  模型权重: {'OK' if found_weight else 'MISSING'}")
        print(f"  tokenizer: {'OK' if found_tokenizer else 'MISSING'}")

        print()
        print("下载完成！文件列表：")
        for root, dirs, files in os.walk(LOCAL_DIR):
            for f in files:
                filepath = os.path.join(root, f)
                size_mb = os.path.getsize(filepath) / (1024 * 1024)
                rel_path = os.path.relpath(filepath, LOCAL_DIR)
                print(f"  {rel_path} ({size_mb:.2f} MB)")

        print()
        print("=" * 60)
        print("✅ 模型下载完成！")
        print("=" * 60)

    except Exception as e:
        print()
        print(f"[ERROR] 下载失败: {e}")
        print()
        print("替代方案：")
        print("1. 手动访问 https://hf-mirror.com/BAAI/bge-m3/tree/main")
        print("2. 下载以下文件到 ./bge-m3 目录：")
        print("   - config.json")
        print("   - pytorch_model.bin 或 model.safetensors")
        print("   - tokenizer.json")
        print("   - tokenizer_config.json")
        print("   - vocab.txt")
        print("   - sentencepiece.bpe.model")
        print("   - special_tokens_map.json")
        sys.exit(1)


if __name__ == "__main__":
    main()
