#!/usr/bin/env python
"""LLM 多维度评测系统 — 主入口

用法:
  python run.py                  # 使用 config.yaml 中的配置运行
  python run.py --mock           # 使用 Mock 模型（无 API 调用，用于测试框架）
  python run.py --model gpt4     # 仅运行某个模型
"""

import argparse
import json
import sys
from pathlib import Path


def load_config(path: str = "config.yaml") -> dict:
    p = Path(path)
    if not p.exists():
        print(f"[信息] 未找到 {path}，使用默认配置")
        return {}
    try:
        import yaml
        with open(p, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        pass
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        pass
    jp = Path(path).with_suffix(".json")
    if jp.exists():
        with open(jp, "r", encoding="utf-8") as f:
            cfg = json.load(f) or {}
            if cfg.get("models"):
                return cfg
    config = {}
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and ":" in line:
                key, val = line.split(":", 1)
                config[key.strip()] = val.strip()
    return config

def build_mock_config() -> dict:
    """生成使用 Mock 模型的测试配置。"""
    return {
        "models": {
            "mock-model-perfect": {
                "provider": "mock",
                "display_name": "Mock-Model (Perfect)",
                "mode": "perfect",
            },
            "mock-model-mediocre": {
                "provider": "mock",
                "display_name": "Mock-Model (Mediocre)",
                "mode": "mediocre",
            },
        },
        "system_prompt": "你是一个有帮助的AI助手。",
    }


def main():
    parser = argparse.ArgumentParser(
        description="LLM 多维度评测系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run.py --mock                 使用 Mock 模型测试框架
  python run.py --mock --model perfect 仅运行某个 Mock 模型
  python run.py -c config.yaml         使用自定义配置
  python run.py --model gpt4           仅运行配置中的 gpt4 模型
        """,
    )
    parser.add_argument("-c", "--config", default="config.yaml", help="配置文件路径")
    parser.add_argument("--mock", action="store_true", help="使用 Mock 模型（无 API 调用）")
    parser.add_argument("--model", type=str, default=None, help="仅运行指定的模型")
    args = parser.parse_args()

    # Load config
    if args.mock:
        config = build_mock_config()
        print("=" * 60)
        print("  LLM 多维度评测系统 — Mock 模式")
        print("  使用模拟模型测试框架（无需 API 密钥）")
        print("=" * 60)
    else:
        config = load_config(args.config)
        if not config.get("models"):
            print("[信息] config.yaml 中未配置模型，切换到 Mock 模式演示")
            print("  提示：配置真实的 API key 后即可评测真实模型")
            config = build_mock_config()

    # Filter specific model if requested
    if args.model and config.get("models"):
        if args.model in config["models"]:
            config["models"] = {args.model: config["models"][args.model]}
        else:
            print(f"[警告] 配置中未找到模型 '{args.model}'，将运行全部模型")

    # Add project root to sys.path so imports work
    project_root = Path(__file__).parent.resolve()
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    # Run evaluation
    from src.evaluation.runner import EvalRunner

    runner = EvalRunner(config)
    result = runner.run_full()

    if not result:
        print("[错误] 评测运行失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
