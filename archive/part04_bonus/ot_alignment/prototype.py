"""原型兼容入口：现统一调用完成版，避免旧 uint8 共现溢出影响结果。

推荐运行：python -m part04_bonus.ot_alignment.run
原有 python -m part04_bonus.ot_alignment.prototype 命令仍可用，参数同 run。
"""

from .analysis import CATEGORIES as CATS, skill_embeddings  # noqa: F401
from .run import main


if __name__ == "__main__":
    main()
