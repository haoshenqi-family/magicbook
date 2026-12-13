# 阅读与音频播放快捷键

## 功能

- 空格切换整本连播/TED 原声、当前单段朗读或划词发音、新概念课级音频、独立 MP3 播放器与可见原生音频/视频。
- Esc 关闭设置弹框、AI 抽屉、邮件弹层和允许键盘退出的 Bootstrap 模态；阅读器划词气泡、右键菜单与批注继续使用各自的分层退出。

## 实现与边界

共享脚本 `cps/static/js/shortcuts.js` 加载于主站布局、EPUB、漫画和 MP3 独立骨架。EPUB `rendered` 后给同源正文 document 绑定 `MBShortcuts.bindFrame()`；空格与 Esc 分别通过可取消的 `mb-shortcuts:frame-space` 和 `mb-shortcuts:frame-escape` 中继到主文档。

空格优先调用 `ReaderTts.togglePlayback()` 与 `ReaderSelection.togglePlayback()`，避免直接操纵内部音频造成状态脱节；其余页面复用既有播放按钮。加载中的单段 AI 朗读属于播放会话，空格不另起整本连播。

输入/编辑控件、按钮、链接、IME 组合、长按和 Ctrl/Meta/Alt 组合键不接管。弹框打开时不播放背景音频；无播放器时保留空格滚屏。Esc 每次只退出一层；禁用键盘退出的 Bootstrap 模态不强行关闭。
