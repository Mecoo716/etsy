# Codex 生图本地前置配置通用指南

本文用于帮助任意用户在本机完成 Codex 生图所需的基础环境配置。你可以自己按照步骤操作，也可以把这份 Markdown 交给 Codex，让 Codex 根据你的系统环境协助执行配置。

最后更新：2026-05-27

## 适用范围

本文适用于以下环境：

- Windows PowerShell
- Windows CMD
- WSL
- macOS Terminal

配置目标：

- 设置 `OPENAI_API_KEY`
- 按需设置 `OPENAI_BASE_URL`
- 验证 Codex 是否能读取本地生图配置

## 给 Codex 的执行说明

如果你正在让 Codex 执行本文，请按下面流程完成：

1. 先识别用户当前系统：Windows、WSL 或 macOS。
2. 向用户确认是否已经准备好 API Key。
3. 如果用户使用官方 OpenAI API，通常只设置 `OPENAI_API_KEY`。
4. 如果用户使用公司网关、代理、私有部署或兼容 OpenAI API 的服务，需要同时设置 `OPENAI_BASE_URL`。
5. 不要在聊天中完整回显真实 API Key。
6. 完成配置后，帮助用户重新打开终端或重新加载 shell 配置。
7. 最后用“验证配置”部分确认 Codex 能否正常调用生图能力。

## 需要提前准备的信息

请先准备以下信息：

```text
OPENAI_API_KEY=<你的 API Key>
OPENAI_BASE_URL=<你的 API Base URL，可选>
```

示例：

```text
OPENAI_API_KEY=<你的 API Key>
OPENAI_BASE_URL=https://your-api-domain.example.com/v1
```

注意：

- 不要把真实 API Key 提交到 Git、截图、聊天记录或前端代码中。
- `OPENAI_BASE_URL` 不是所有用户都必须设置。
- 如果使用官方 OpenAI API，很多工具默认会使用 `https://api.openai.com/v1`。
- 如果使用团队提供的网关、代理或兼容 OpenAI API 的服务，请使用团队给你的完整地址。
- `OPENAI_BASE_URL` 通常需要包含 `/v1`，例如 `https://your-api-domain.example.com/v1`。

## 快速选择

根据你的系统选择对应章节：

- Windows 用户优先使用 [Windows PowerShell](#windows-powershell)
- 传统命令行用户使用 [Windows CMD](#windows-cmd)
- WSL 用户使用 [WSL](#wsl)
- macOS 用户使用 [macOS](#macos)

## Windows PowerShell

PowerShell 适用于 Windows Terminal、PowerShell 7 和系统自带 Windows PowerShell。

### 临时设置

只对当前 PowerShell 窗口有效，关闭窗口后失效：

```powershell
$env:OPENAI_API_KEY = "<你的 API Key>"
$env:OPENAI_BASE_URL = "<你的 API Base URL>"
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```powershell
$env:OPENAI_API_KEY = "<你的 API Key>"
```

查看是否设置成功：

```powershell
echo $env:OPENAI_API_KEY
echo $env:OPENAI_BASE_URL
```

### 永久设置

写入当前 Windows 用户环境变量。执行后需要重新打开终端，部分 IDE 或 Codex 客户端也需要重启：

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "<你的 API Key>", "User")
[Environment]::SetEnvironmentVariable("OPENAI_BASE_URL", "<你的 API Base URL>", "User")
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "<你的 API Key>", "User")
```

重新打开 PowerShell 后验证：

```powershell
echo $env:OPENAI_API_KEY
echo $env:OPENAI_BASE_URL
```

### 删除变量

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", $null, "User")
[Environment]::SetEnvironmentVariable("OPENAI_BASE_URL", $null, "User")
```

## Windows CMD

CMD 适用于传统命令提示符。

### 临时设置

只对当前 CMD 窗口有效：

```bat
set OPENAI_API_KEY=<你的 API Key>
set OPENAI_BASE_URL=<你的 API Base URL>
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```bat
set OPENAI_API_KEY=<你的 API Key>
```

查看是否设置成功：

```bat
echo %OPENAI_API_KEY%
echo %OPENAI_BASE_URL%
```

### 永久设置

写入当前 Windows 用户环境变量。执行后需要重新打开终端：

```bat
setx OPENAI_API_KEY "<你的 API Key>"
setx OPENAI_BASE_URL "<你的 API Base URL>"
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```bat
setx OPENAI_API_KEY "<你的 API Key>"
```

注意：`setx` 不会修改当前 CMD 窗口里的变量，必须打开新的 CMD 窗口后才会生效。

### 删除变量

CMD 没有像 `setx` 一样直观的删除命令，建议在 PowerShell 中执行：

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", $null, "User")
[Environment]::SetEnvironmentVariable("OPENAI_BASE_URL", $null, "User")
```

也可以打开 Windows 系统设置，在“环境变量”界面中手动删除。

## WSL

WSL 使用 Linux shell。下面示例以 Bash 为例，适用于 Ubuntu on WSL 等发行版。

### 临时设置

只对当前 WSL 终端有效：

```bash
export OPENAI_API_KEY="<你的 API Key>"
export OPENAI_BASE_URL="<你的 API Base URL>"
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```bash
export OPENAI_API_KEY="<你的 API Key>"
```

查看是否设置成功：

```bash
echo "$OPENAI_API_KEY"
echo "$OPENAI_BASE_URL"
```

### 永久设置

如果你使用 Bash，写入 `~/.bashrc`：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.bashrc
printf 'export OPENAI_BASE_URL="<你的 API Base URL>"\n' >> ~/.bashrc
source ~/.bashrc
```

如果不需要设置 `OPENAI_BASE_URL`，只写入：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.bashrc
source ~/.bashrc
```

如果你使用 Zsh，写入 `~/.zshrc`：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.zshrc
printf 'export OPENAI_BASE_URL="<你的 API Base URL>"\n' >> ~/.zshrc
source ~/.zshrc
```

查看当前 shell：

```bash
echo "$SHELL"
```

### 从 Windows 环境变量同步到 WSL

Windows 和 WSL 的 shell 环境不同。即使你已经在 Windows 中设置了环境变量，WSL 也不一定会自动读取。建议在 WSL 的 `~/.bashrc` 或 `~/.zshrc` 中单独设置。

### 删除变量

打开对应 shell 配置文件，删除这两行：

```bash
export OPENAI_API_KEY="<你的 API Key>"
export OPENAI_BASE_URL="<你的 API Base URL>"
```

然后重新加载：

```bash
source ~/.bashrc
```

如果当前窗口还保留旧变量，可以临时取消：

```bash
unset OPENAI_API_KEY
unset OPENAI_BASE_URL
```

## macOS

macOS 默认终端通常使用 Zsh。旧系统或自定义配置可能使用 Bash。

### 临时设置

只对当前终端窗口有效：

```bash
export OPENAI_API_KEY="<你的 API Key>"
export OPENAI_BASE_URL="<你的 API Base URL>"
```

如果不需要设置 `OPENAI_BASE_URL`，只执行：

```bash
export OPENAI_API_KEY="<你的 API Key>"
```

查看是否设置成功：

```bash
echo "$OPENAI_API_KEY"
echo "$OPENAI_BASE_URL"
```

### 永久设置

如果你使用 Zsh，写入 `~/.zshrc`：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.zshrc
printf 'export OPENAI_BASE_URL="<你的 API Base URL>"\n' >> ~/.zshrc
source ~/.zshrc
```

如果不需要设置 `OPENAI_BASE_URL`，只写入：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.zshrc
source ~/.zshrc
```

如果你使用 Bash，写入 `~/.bash_profile`：

```bash
printf '\nexport OPENAI_API_KEY="<你的 API Key>"\n' >> ~/.bash_profile
printf 'export OPENAI_BASE_URL="<你的 API Base URL>"\n' >> ~/.bash_profile
source ~/.bash_profile
```

查看当前 shell：

```bash
echo "$SHELL"
```

### 删除变量

打开 `~/.zshrc` 或 `~/.bash_profile`，删除这两行：

```bash
export OPENAI_API_KEY="<你的 API Key>"
export OPENAI_BASE_URL="<你的 API Base URL>"
```

然后重新加载配置文件：

```bash
source ~/.zshrc
```

如果当前窗口还保留旧变量，可以临时取消：

```bash
unset OPENAI_API_KEY
unset OPENAI_BASE_URL
```

## 验证配置

完成环境变量配置后，请重新打开 Codex 或重新打开运行 Codex 的终端。

然后在 Codex 中输入类似请求：

```text
请使用 image2 帮我生成一张图片：一只白色马克杯放在木质书桌上，窗边自然光，写实风格。
```

如果能正常返回图片，说明本地生图配置已经生效。

如果返回鉴权失败、无法连接 API、模型不可用等错误，请检查：

- `OPENAI_API_KEY` 是否正确。
- `OPENAI_BASE_URL` 是否需要设置。
- `OPENAI_BASE_URL` 是否包含 `/v1`。
- API Key 是否有生图模型权限。
- Codex 是否已经重启并读取到最新环境变量。

## 常见问题

### 是否所有人都必须设置 OPENAI_BASE_URL

不是。使用官方 OpenAI API 时，很多 SDK 或工具会默认使用官方 API 地址。只有在使用代理、网关、镜像、私有部署或兼容 OpenAI API 的第三方服务时，才通常需要设置 `OPENAI_BASE_URL`。

### OPENAI_BASE_URL 应该怎么写

请优先使用服务提供方给出的完整地址。常见格式如下：

```text
https://your-api-domain.example.com/v1
```

不要重复写成：

```text
https://your-api-domain.example.com/v1/v1
```

### 已经设置了变量，但 Codex 读不到

通常是因为 Codex 或终端启动时还没有读取到新的环境变量。请重新打开终端、重启 Codex、重启 IDE 或重启相关服务后再试。

### Windows 设置后 WSL 读不到

Windows 和 WSL 的 shell 环境不同。建议在 WSL 的 `~/.bashrc` 或 `~/.zshrc` 中单独设置。

### 可以把 API Key 写进代码里吗

不建议。API Key 应该从环境变量、服务端密钥管理系统或部署平台的 secret 配置中读取，不要写进前端代码或公开仓库。

### 如何确认变量已经存在

Windows PowerShell：

```powershell
echo $env:OPENAI_API_KEY
echo $env:OPENAI_BASE_URL
```

Windows CMD：

```bat
echo %OPENAI_API_KEY%
echo %OPENAI_BASE_URL%
```

macOS、Linux、WSL：

```bash
echo "$OPENAI_API_KEY"
echo "$OPENAI_BASE_URL"
```

如果输出为空，说明变量没有设置成功，或当前终端还没有重新加载配置。
