import os
import subprocess

import pytest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUPPETEER = os.path.join(
    ROOT, "..", "ops", "tools", "integration-suite", "browser", "node_modules", "puppeteer-core"
)


def run_puppeteer(script):
    if not os.path.isdir(PUPPETEER):
        pytest.skip("集成套件 puppeteer-core 未安装")
    result = subprocess.run(
        ["node", "--input-type=module", "-"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=45,
        input=script,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result


def test_shortcuts_real_browser_keys_and_epub_frame():
    result = run_puppeteer(r"""
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const root = process.cwd();
const puppeteer = require(path.join(root, '../ops/tools/integration-suite/browser/node_modules/puppeteer-core'));
const candidates = [
  process.env.CHROME_PATH,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
].filter(Boolean);
const executablePath = candidates.find((candidate) => fs.existsSync(candidate));
assert.ok(executablePath, '需要本机 Chrome；也可用 CHROME_PATH 指定');
const browser = await puppeteer.launch({
  executablePath, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage'],
});
const page = await browser.newPage();
const script = fs.readFileSync(path.join(root, 'cps/static/js/shortcuts.js'), 'utf8');
const key = async (value, frame = page) => {
  await frame.evaluate(() => { window.__lastKeyDefaultPrevented = null; });
  if (frame === page) {
    await frame.keyboard.press(value === ' ' ? 'Space' : 'Escape');
  } else {
    await frame.evaluate(keyName => document.body.dispatchEvent(new KeyboardEvent('keydown', {
      key: keyName, code: keyName === ' ' ? 'Space' : 'Escape',
      bubbles: true, cancelable: true,
    })), value);
  }
  const prevented = await frame.evaluate(() => window.__lastKeyDefaultPrevented);
  assert.notEqual(prevented, null, '测试监听器必须收到键盘事件');
  return prevented;
};

try {
  await page.setContent(`<body>
    <button id="tts-book">listen</button><button id="nce-play" style="display:none">nce</button>
    <main id="mainContent" tabindex="-1"></main>
    <input id="text"><button id="native-button">native</button>
    <div class="modal md-effect-1" id="settings-modal"><div class="closer"></div></div>
  </body>`);
  await page.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    window.listens = 0; window.closes = 0; window.nativeClicks = 0; window.relayed = 0;
    document.querySelector('#tts-book').onclick = () => window.listens++;
    document.querySelector('.closer').onclick = () => {
      window.closes++;
      document.querySelector('#settings-modal').classList.remove('md-show');
    };
    document.querySelector('#native-button').onclick = () => window.nativeClicks++;
    [' ', 'Escape'].forEach((key) => document.addEventListener('keydown', (event) => {
      if (event.key === key) window.__lastKeyDefaultPrevented = event.defaultPrevented;
    }));
  }, script);

  assert.equal(await key(' '), true);
  assert.equal(await page.evaluate(() => window.listens), 1, '空格复用整本朗读按钮');
  await key(' ');
  assert.equal(await page.evaluate(() => window.listens), 2, '再次空格暂停/继续');

  await page.evaluate(() => {
    window.ReaderTts = { togglePlayback: () => { window.paragraphToggles = (window.paragraphToggles || 0) + 1; return true; } };
  });
  await key(' ');
  assert.equal(await page.evaluate(() => window.paragraphToggles), 1);
  assert.equal(await page.evaluate(() => window.listens), 2, '单段朗读时不得启动整本连播');

  await page.focus('#text');
  assert.equal(await key(' '), false);
  assert.equal(await page.evaluate(() => window.paragraphToggles), 1, '输入框不触发');
  await page.focus('#native-button');
  assert.equal(await key(' '), false);
  assert.equal(await page.evaluate(() => window.nativeClicks), 1, '按钮保留原生空格点击');
  await page.evaluate(() => { document.querySelector('#native-button').blur(); document.querySelector('#settings-modal').classList.add('md-show'); });
  assert.equal(await key(' '), false, '弹框打开时不播放背后的音频');
  assert.equal(await key('Escape'), true);
  assert.equal(await page.evaluate(() => window.closes), 1, 'Esc 使用设置弹框既有关闭按钮');
  assert.equal(await page.evaluate(() => document.querySelector('#settings-modal').classList.contains('md-show')), false);

  const framePage = await browser.newPage();
  try {
    await framePage.setContent('<body><iframe id="book"></iframe></body>');
    await framePage.evaluate((source) => {
      const script = document.createElement('script'); script.textContent = source;
      document.head.appendChild(script);
      window.relayed = 0;
      document.addEventListener('mb-shortcuts:frame-escape', () => window.relayed++);
      window.MBShortcuts.bindFrame(document.querySelector('#book').contentDocument);
    }, script);
    const child = await (await framePage.$('#book')).contentFrame();
    await child.evaluate(() => {
      document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; }, true);
    });
    await key('Escape', child);
    assert.equal(await framePage.evaluate(() => window.relayed), 1, 'iframe Esc 中继给主文档浮层');
    await child.evaluate(() => { window.parent.ReaderTranslation = { isOpen: () => true }; });
    await key('Escape', child);
    assert.equal(await framePage.evaluate(() => window.relayed), 2, 'iframe Esc 事件仍会进入主文档分层处理');
    await framePage.evaluate(() => {
      window.__parentEscapes = 0;
      document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') window.__parentEscapes++;
      });
    });
    await child.evaluate(() => {
      window.parent.ReaderTranslation = { isOpen: () => false };
      window.parent.ReaderSelection = {
        isPopoverOpen: () => true,
        isMenuOpen: () => false,
      };
    });
    await key('Escape', child);
    assert.equal(await framePage.evaluate(() => window.__parentEscapes), 0, '划词气泡或菜单打开时不得连关主文档浮层');
    await child.evaluate(() => {
      window.parent.ReaderSelection = {
        isPopoverOpen: () => false,
        isMenuOpen: () => true,
      };
    });
    await key('Escape', child);
    assert.equal(await framePage.evaluate(() => window.__parentEscapes), 0, '划词菜单打开时不得连关主文档浮层');
    await framePage.evaluate((source) => {
      document.querySelector('#book').remove();
      document.body.insertAdjacentHTML('beforeend', '<button id="tts-book">listen</button>');
      window.parentListens = 0;
      document.querySelector('#tts-book').onclick = () => window.parentListens++;
      const frame = document.createElement('iframe'); frame.id = 'book';
      document.body.appendChild(frame);
      window.MBShortcuts.bindFrame(frame.contentDocument);
    }, script);
    const playbackChild = await (await framePage.$('#book')).contentFrame();
    await playbackChild.evaluate(() => {
      document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
    });
    assert.equal(await key(' ', playbackChild), true, 'EPUB 正文空格由主阅读器接管并阻止滚屏');
    assert.equal(await framePage.evaluate(() => window.parentListens), 1, 'EPUB 正文空格触发主阅读器播放');
  } finally {
    await framePage.close();
  }

  const ncePage = await browser.newPage();
  await ncePage.setContent('<body><main id="mainContent"><input id="ime"><button id="nce-play">nce</button></main></body>');
  await ncePage.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    window.nce = 0; document.querySelector('#nce-play').onclick = () => window.nce++;
    document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
  }, script);
  assert.equal(await key(' ', ncePage), true);
  assert.equal(await ncePage.evaluate(() => window.nce), 1, 'NCE 播放器空格生效');
  for (const init of [{ repeat: true }, { isComposing: true }, { ctrlKey: true }]) {
    await ncePage.evaluate((options) => document.body.dispatchEvent(new KeyboardEvent('keydown', {
      key: ' ', code: 'Space', bubbles: true, cancelable: true, ...options,
    })), init);
  }
  assert.equal(await ncePage.evaluate(() => window.nce), 1, '长按、IME 与组合键不触发');
  await ncePage.close();

  const mp3Page = await browser.newPage();
  await mp3Page.setContent('<body><a href="#play" class="sm2-inline-button sm2-icon-play-pause">Play / Pause</a></body>');
  await mp3Page.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    window.mp3Clicks = 0;
    document.querySelector('.sm2-icon-play-pause').onclick = (event) => {
      event.preventDefault(); window.mp3Clicks++;
    };
    document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
  }, script);
  assert.equal(await key(' ', mp3Page), true);
  assert.equal(await mp3Page.evaluate(() => window.mp3Clicks), 1, 'MP3 复用 SoundManager 播放按钮');
  await mp3Page.close();

  const audioPage = await browser.newPage();
  await audioPage.setContent('<body><audio id="audio" controls src="test.mp3"></audio></body>');
  await audioPage.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    window.calls = [];
    const audio = document.querySelector('audio');
    audio.play = () => { window.calls.push('play'); audio.paused = false; return Promise.resolve(); };
    audio.pause = () => { window.calls.push('pause'); audio.paused = true; };
    Object.defineProperty(audio, 'paused', { configurable: true, writable: true, value: true });
    document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
  }, script);
  await key(' ', audioPage);
  await audioPage.evaluate(() => { document.querySelector('audio').paused = false; });
  await key(' ', audioPage);
  assert.deepEqual(await audioPage.evaluate(() => window.calls), ['play', 'pause'], '可见原生音频直接切换');
  await audioPage.close();

  const emptyPage = await browser.newPage();
  await emptyPage.setContent('<body></body>');
  await emptyPage.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
  }, script);
  assert.equal(await key(' ', emptyPage), false, '无播放器时保留空格滚屏');
  await emptyPage.close();

  const overlayPage = await browser.newPage();
  await overlayPage.setContent('<body><div id="buddy-mail-popover" class="open"><button id="buddy-mail-close"></button></div><div id="ai-companion-drawer" class="open"><button id="ai-companion-close"></button></div><div class="modal in"><button data-dismiss="modal"></button></div></body>');
  await overlayPage.evaluate((source) => {
    const script = document.createElement('script'); script.textContent = source;
    document.head.appendChild(script);
    window.jQuery = (node) => ({ modal: () => { node.classList.remove('in'); } });
    window.jQuery.fn = { modal: () => {} };
    document.querySelector('#buddy-mail-close').onclick = () => document.querySelector('#buddy-mail-popover').classList.remove('open');
    document.querySelector('#ai-companion-close').onclick = () => document.querySelector('#ai-companion-drawer').classList.remove('open');
    document.addEventListener('keydown', (event) => { window.__lastKeyDefaultPrevented = event.defaultPrevented; });
  }, script);
  for (const selector of ['#buddy-mail-popover', '#ai-companion-drawer', '.modal']) {
    assert.equal(await key('Escape', overlayPage), true);
    assert.equal(await overlayPage.evaluate((target) => {
      const node = document.querySelector(target);
      return node.classList.contains('open') || node.classList.contains('in');
    }, selector), false, selector + ' Esc 关闭');
  }
  await overlayPage.close();
  console.log('PASS: 真实 Chrome 空格/暂停、NCE、输入保护、设置 Esc、EPUB iframe 与原生音频');
} finally {
  await browser.close();
}
""")
    assert "PASS:" in result.stdout


def test_shortcuts_loaded_by_all_player_shells():
    for template in ("layout.html", "read.html", "readcbr.html", "listenmp3.html"):
        with open(os.path.join(ROOT, "cps", "templates", template), encoding="utf-8") as handle:
            assert "js/shortcuts.js" in handle.read(), template
    with open(os.path.join(ROOT, "cps/static/js/reading/epub.js"), encoding="utf-8") as handle:
        assert "MBShortcuts.bindFrame(content.document)" in handle.read()
