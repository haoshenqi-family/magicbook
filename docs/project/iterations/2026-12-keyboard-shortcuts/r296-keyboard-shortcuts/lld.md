# R296 阅读与音频播放快捷键

状态：开发完成待验收

## 范围与交互口径

- 空格切换 EPUB 整本连播/TED 原声、单段朗读、划词发音、新概念课级音频、独立 MP3 播放器，以及普通页面中可见的原生音频/视频。
- Esc 关闭阅读器/漫画设置弹框；正文 iframe 内 Esc 也中继给主文档，沿用现有划词气泡、批注、AI 抽屉、邮件与 Bootstrap 模态的关闭顺序。
- 输入框、可编辑区、原生按钮/链接、组合输入、按键长按与带 Ctrl/Meta/Alt 的快捷键不接管；没有可播放对象时不阻止空格滚屏。弹框打开时不启动背后的音频。

## 实现

新增 `cps/static/js/shortcuts.js`，主站布局、EPUB 与漫画独立骨架、MP3 独立页加载。EPUB `rendered` 钩子给同源正文 document 补绑一次键盘监听。

空格优先调用阅读器状态机：`ReaderTts.togglePlayback()` 处理当前单段音频或浏览器语音，`ReaderSelection.togglePlayback()` 处理当前划词音频/语音；无当前单段才触发 `#tts-book`，随后依次是 `#nce-play`、SoundManager 播放按钮与可见原生媒体。播放失败沿用现有错误反馈。

Esc 补齐 `.modal.md-show`、AI 抽屉、邮件弹层与允许键盘退出的 Bootstrap 模态，沿用关闭按钮或既有 jQuery 接口；阅读器划词气泡与批注的分层仍由原模块处理。漫画弹框点击既有 `.closer` 以恢复正文焦点。

## 验证与回滚

真实 Chrome 验证按键分发、播放暂停、输入/IME/长按保护、设置弹框与 iframe；相关 Python 阅读器守卫和路由/集成覆盖守卫回归。回滚删除共享脚本与加载点、两个播放状态机的薄切换 API，无数据或接口迁移。
