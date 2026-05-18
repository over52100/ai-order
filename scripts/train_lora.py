"""
可选进阶：LoRA 微调占位脚本。

主应用（Gradio + RAG + Agent）不依赖本文件；仅在你要做「领域对话 / 指令」微调时使用。
建议先准备 JSONL，每行一个 JSON：{"instruction": "...", "output": "..."}。

用法示例（需自行安装 transformers peft datasets accelerate torch，并具备 GPU）：

  python scripts/train_lora.py --verify
  python scripts/train_lora.py --write-example

完整训练管线因模型与硬件差异较大，请参考 HuggingFace PEFT 官方文档按需扩展本脚本。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "data" / "lora_train.example.jsonl"


def cmd_verify() -> int:
    try:
        import accelerate  # noqa: F401
        import datasets  # noqa: F401
        import peft  # noqa: F401
        import torch  # noqa: F401
        import transformers  # noqa: F401
    except ImportError as e:
        print("缺少依赖，请先安装：pip install transformers peft datasets accelerate torch")
        print(f"详情: {e}")
        return 1
    print("依赖检查通过（transformers / peft / datasets / accelerate / torch）。")
    return 0


def cmd_write_example() -> int:
    EXAMPLE.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {
            "instruction": "用户说想吃清淡一点的午餐，预算 40 元以内。",
            "output": "推荐清蒸鲈鱼配米饭，再加一份时蔬，总价约 38 元，清淡少油。",
        },
        {
            "instruction": "用户问你们有什么招牌面？",
            "output": "本店招牌是红烧牛肉面，汤底熬制 6 小时，可加卤蛋与青菜。",
        },
        {
            "instruction": "用户要下单两杯奶茶，一杯少糖去冰。",
            "output": "已记录：奶茶 x2，其中一杯少糖去冰；请确认规格后为您生成订单。",
        },
    ]
    with open(EXAMPLE, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"已写入示例数据: {EXAMPLE}")
    print("可复制为 data/lora_train.jsonl 后，再在本脚本中接入你的训练逻辑。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="LoRA 微调（可选）")
    parser.add_argument("--verify", action="store_true", help="检查微调相关依赖是否已安装")
    parser.add_argument("--write-example", action="store_true", help="生成示例 JSONL 数据路径说明")
    args = parser.parse_args()

    if args.verify:
        return cmd_verify()
    if args.write_example:
        return cmd_write_example()

    print("本脚本为可选进阶用途，默认不执行训练。")
    print("  python scripts/train_lora.py --verify       # 检查环境")
    print("  python scripts/train_lora.py --write-example # 生成示例 JSONL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
