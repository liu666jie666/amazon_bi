
#!/bin/bash

# 设置错误发生时立即退出
set -e

# 定义项目根目录和后端目录
PROJECT_ROOT="/var/www/amazon_analytics"
BACKEND_DIR="$PROJECT_ROOT/backend"

# 定义虚拟环境路径 (假设使用 .venv)
VENV_PATH="$BACKEND_DIR/myvenv"

# 定义日志文件
LOG_FILE="$BACKEND_DIR/log1.out"

echo "========================================"
echo "🚀 正在启动 Amazon Analytics Backend..."
echo "========================================"

# 1. 进入后端目录
cd "$BACKEND_DIR"

# 2. 检查虚拟环境是否存在
if [ ! -d "$VENV_PATH" ]; then
    echo "❌ 错误: 虚拟环境不存在于 $VENV_PATH"
    echo "💡 提示: 请先运行 'python3 -m venv myvenv' 创建环境"
    exit 1
fi

# 3. 激活虚拟环境
# 注意: 使用 source 或 . 来激活，确保当前 shell 环境被修改
echo "✅ 激活虚拟环境..."
source "$VENV_PATH/bin/activate"

# 4. 验证 uvicorn 是否可用
if ! command -v uvicorn &> /dev/null; then
    echo "❌ 错误: 在虚拟环境中未找到 uvicorn"
    echo "💡 提示: 请激活环境后运行 'pip install uvicorn'"
    deactivate
    exit 1
fi

echo "✅ 虚拟环境已激活: $VIRTUAL_ENV"
echo "📦 Python 版本: $(python --version)"

# 5. 启动 Uvicorn
# --host 0.0.0.0 允许外部访问
# --reload 仅在开发环境使用，生产环境请移除
# > log1.out 2>&1 将标准输出和错误输出重定向到日志文件
# & 在后台运行
echo "🔥 启动 Uvicorn 服务..."
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload > "$LOG_FILE" 2>&1 &

# 获取进程 ID
UVICORN_PID=$!

echo "========================================"
echo "✅ 服务已在后台启动!"
echo "🆔 PID: $UVICORN_PID"
echo "📄 日志文件: $LOG_FILE"
echo "🌐 访问地址: http://127.0.0.1:8000"
echo "========================================"

# 可选：等待几秒检查进程是否存活
sleep 2
if ps -p $UVICORN_PID > /dev/null; then
    echo "✨ 进程运行正常"
else
    echo "⚠️ 警告: 进程似乎已退出，请检查日志: tail -f $LOG_FILE"
fi
