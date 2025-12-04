# AeroNetB FastAPI 应用使用说明与打包指南

本项目是一个基于 FastAPI + SQLAlchemy 的简易管理后台，包含用户认证与以下核心数据表的 CRUD 接口：
- 生产环节记录（4.2.1）
- 生产设备关联（4.2.2 新增关联表）
- 原材料溯源关联（4.2.2 原材料溯源关联表）

目录结构（关键项）：
- main.py：FastAPI 应用入口
- models.py：SQLAlchemy 模型定义
- static/：静态资源（CSS 等）
- templates/：Jinja2 模板（如仪表盘）
- build_exe.py：使用 PyInstaller 打包 exe 的脚本
- requirements.txt：Python 依赖列表

## 环境要求
- 操作系统：Windows
- Python：建议 3.8+（已在 .venv 中使用）

## 安装依赖并运行（开发模式）
1. 建议使用虚拟环境（如果已有 .venv，可激活）：
   - PowerShell 激活示例：
     - 如果已有 .venv：`./.venv/Scripts/Activate.ps1`
     - 也可自行创建：
       - `python -m venv .venv`
       - `./.venv/Scripts/Activate.ps1`
2. 安装依赖：
   - `pip install -r requirements.txt`
3. 启动开发服务器：
   - `python main.py`
   - 默认监听：`http://127.0.0.1:8000`

首次启动会自动创建并注入一个管理员账号：admin / admin123。

### 基本接口
- 登录获取 Token：`POST /auth/login`（使用 OAuth2PasswordRequestForm：username+password）
- 查看当前用户：`GET /me`（需要在 Authorization 头中带 Bearer Token）
- 仪表盘页面：`GET /dashboard`
- 生产环节记录 CRUD：
  - `POST /production-process-records`
  - `GET /production-process-records`
  - `GET /production-process-records/{processrecordid}`
  - `DELETE /production-process-records/{processrecordid}`
- 生产设备关联 CRUD：
  - `POST /production-equipment-relations`
  - `GET /production-equipment-relations`
  - `GET /production-equipment-relations/{relationid}`
  - `DELETE /production-equipment-relations/{relationid}`
- 原材料溯源关联 CRUD：
  - `POST /raw-material-trace-relations`
  - `GET /raw-material-trace-relations`
  - `GET /raw-material-trace-relations/{relationid}`
  - `DELETE /raw-material-trace-relations/{relationid}`

## 打包为单文件 exe
本项目已提供 `build_exe.py`，使用 PyInstaller 进行打包。脚本会：
- 以单文件模式打包 `main.py`
- 注入 `static/` 与 `templates/` 资源目录
- 处理 passlib 的隐藏依赖（pbkdf2）
- 将资源目录复制到 `dist/` 中以确保 exe 运行时可用

### 打包步骤
1. 确保虚拟环境已激活并安装依赖：
   - `./.venv/Scripts/Activate.ps1`（若使用虚拟环境）
   - `pip install -r requirements.txt`
   - 安装 PyInstaller：`pip install pyinstaller`
2. 执行打包脚本：
   - `python build_exe.py`
3. 完成后在 `dist/` 目录下会生成：
   - `main.exe`（单文件可执行）
   - `static/` 与 `templates/` 资源目录（供 exe 访问模板与静态文件）

### 运行打包后的 exe
- 进入 `dist/` 目录，双击运行 `main.exe`
- 也可在 PowerShell 中运行：
  - `./dist/main.exe`
- 默认监听 `http://127.0.0.1:8000`

## 常见问题
- 如果运行 exe 时提示找不到模板或静态资源目录，请确保 `dist/static` 与 `dist/templates` 均存在（打包脚本会自动复制）。
- 如遇到加密或登录失败，检查 `SECRET_KEY` 是否已按需替换为更安全的值（在 `main.py` 顶部）。
- 如果端口占用，可修改 `main.py` 底部的 `uvicorn.run(..., port=8000)` 将端口改为其他可用端口。

## 免责声明
本示例项目仅用于演示与内部测试，不建议在生产环境直接使用。请根据企业安全策略进行配置与加固。
