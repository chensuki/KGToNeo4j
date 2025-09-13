@echo off
echo 知识图谱Neo4j可视化系统启动脚本
echo =====================================

echo 检查Python环境...
python --version
if %errorlevel% neq 0 (
    echo 错误: 未找到Python环境
    pause
    exit /b 1
)

echo 检查虚拟环境...
if not exist ".venv" (
    echo 创建虚拟环境...
    python -m venv .venv
)

echo 激活虚拟环境...
call .venv\Scripts\activate.bat

echo 安装依赖...
pip install -r requirements.txt

echo 启动Web应用...
echo 请在浏览器中访问: http://localhost:8501
streamlit run app.py

pause

