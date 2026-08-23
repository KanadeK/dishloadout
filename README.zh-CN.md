# DishLoadout 中文快速开始

DishLoadout 是一个离线、确定性、零运行时依赖的洗碗机装载求解器。你先用
JSON 描述自家碗篮的候选位置、禁放区、标签和高度限制，再给出本次餐具清单；
程序会精确搜索无碰撞装载方案，并输出可验真的 JSON、顶视 SVG 和无脚本 HTML。

它不是拍照识别、洗净效果模拟、厂商型号库或洗碗机控制器。

> 方案只对你声明的离散几何和约束成立，不代表洗净、卫生、排水、防破损或厂商
> 安全认证。机器说明书和餐具说明书永远优先于示例数据。

## 运行

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.11 或更高版本。

```console
git clone https://github.com/KanadeK/dishloadout.git
cd dishloadout
uv sync --locked

uv run dishloadout validate examples/family-dinner.json
uv run dishloadout plan examples/family-dinner.json --output-dir build/family
uv run dishloadout verify examples/family-dinner.json build/family/plan.json
```

完整示例会放入 15/15 件餐具，生成：

- `plan.json`：稳定、机器可读、可重新验真的 Plan v1；
- `plan.svg`：每层碗篮的顶视装载图；
- `index.html`：单文件、无 JavaScript、无远程资源的报告。

[在线查看同一份生成演示](https://kanadek.github.io/dishloadout/)。

## 真实失败路径

```console
# 碗篮容量不足，但搜索完成并证明当前部分方案最优：退出 1
uv run dishloadout plan examples/overloaded-party.json --output-dir build/party

# 节点预算故意设为 1，不冒充最优解：退出 4
uv run dishloadout plan examples/search-limit.json --output-dir build/limit

# 重复位置 ID，在进入求解器前拒绝：退出 3
uv run dishloadout validate examples/invalid-duplicate-position.json
```

输出目录如果已经存在，程序不会覆盖，退出 5。详细退出码、字段、未分配原因码见
[输入与输出格式](docs/input-format.md)。

## 一键验收

```console
uv run python scripts/check.py
```

该命令会检查锁文件、格式、lint、严格类型、测试与覆盖率、四类示例、演示可复现、
wheel/sdist 打包、全新环境安装和安装后的 CLI。遇到失败按
[修复手册](docs/repair.md) 的对应条目处理，不要删除锁文件或降低质量阈值。

完整英文说明、差异化调研与架构分别见 [README.md](README.md)、
[docs/research.md](docs/research.md) 和 [docs/architecture.md](docs/architecture.md)。
