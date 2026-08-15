# 会议实时翻译与问答助手

Windows 桌面软件：采集系统扬声器（腾讯会议 / 微信语音或视频通话中对方的声音），本地 Whisper 转写，DeepSeek 实时译成中文。若判定为问题，则用 Tavily 联网搜索，再由 DeepSeek 返回可执行方案。

## 使用前准备

1. Windows 10/11
2. [DeepSeek API Key](https://platform.deepseek.com/api_keys)
3. [Tavily API Key](https://app.tavily.com)（可复用 OpenClaw 的 `TAVILY_API_KEY`）
4. 开会时用耳机听对方，保证系统默认播放设备有声音

本软件**不注入**腾讯会议或微信，只录你听到的扬声器声音，也不采集自己的麦克风。

## 开发运行

```powershell
cd E:\桌面\cursor\meeting
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --cache-dir D:\pip-cache -e ".[dev]"
.\.venv\Scripts\python.exe -m meeting_assistant
```

仅测试转写（命令行打印对方原话）：

```powershell
.\.venv\Scripts\python.exe -m meeting_assistant transcribe
```

运行测试：

```powershell
.\.venv\Scripts\python.exe -m pytest
```

模型与缓存固定下载到 `D:\meeting-assistant\`，不会写到 C 盘。

## 打包（不含源码）

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

生成目录：`D:\meeting-assistant\dist\MeetingAssistant\MeetingAssistant.exe`

## 界面说明

- **开始听 / 停止**：采集系统扬声器
- 左侧：对方原话与中文译文
- 右侧：提问时的检索方案（结论、步骤、来源）
- **搜索当前句**：强制对最新一句做联网检索
- 托盘图标可显示窗口或退出
