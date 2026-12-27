"""R301 Petdex v1 动画皮肤守卫：渲染、接入、安全边界与静态降级同一套口径。"""

from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
CPS = ROOT / "cps"
SPRITE_JS = CPS / "static/js/buddy-sprite.js"
AI_JS = CPS / "static/js/ai_chat.js"
BUDDY_JS = CPS / "static/js/buddy.js"
AI_CSS = CPS / "static/css/ai_chat.css"
BUDDY_CSS = CPS / "static/css/buddy.css"
AI_PANEL = CPS / "templates/ai_chat_panel.html"
BUDDY_PAGE = CPS / "templates/buddy.html"


def read(path):
    return path.read_text(encoding="utf-8")


def test_assets_load_in_order_and_preserve_static_fallback():
    panel = read(AI_PANEL)
    page = read(BUDDY_PAGE)
    assert panel.index("js/buddy-sprite.js") < panel.index("js/ai_chat.js")
    assert page.index("js/buddy-sprite.js") < page.index("js/buddy.js")
    assert 'id="ai-companion-fab-img"' in panel
    assert 'id="ai-companion-fab-sprite"' in panel
    assert 'width="192" height="208" aria-hidden="true" hidden' in panel
    assert "buddy-sprite-preview" in read(BUDDY_JS)
    assert 'img.className = "buddy-avatar"' in read(BUDDY_JS)


def test_fab_switches_to_canvas_only_after_both_images_are_ready():
    source = read(AI_JS)
    assert "staticReady && spriteReady" in source
    assert 'addClass("has-buddy")' in source
    assert 'classList.remove("has-sprite")' in source
    assert "onUnavailable: function ()" in source
    assert "triggerBuddySprite(\"waving\")" in source
    assert "triggerBuddySprite(\"failed\")" in source
    assert "setBuddySpriteBaseState(\"thinking\")" in source
    assert "setBuddySpriteBaseState(\"waiting\")" in source


def test_both_surfaces_share_the_canvas_renderer():
    sprite_source = read(SPRITE_JS)
    assert sprite_source.count("window.MBBuddySprite =") == 1
    assert sprite_source.count("function attach(") == 1
    assert "window.MBBuddySprite.attach" in read(AI_JS)
    assert "window.MBBuddySprite.attach" in read(BUDDY_JS)
    assert "IntersectionObserver" in read(BUDDY_JS)
    assert "setPaused" in read(BUDDY_JS)


def test_runtime_is_same_origin_and_does_not_write_storage():
    sprite_source = read(SPRITE_JS)
    production = "\n".join(
        read(path) for path in (SPRITE_JS, AI_JS, BUDDY_JS, AI_PANEL, BUDDY_PAGE)
    )
    assert "petdex.dev" not in production
    assert "assets.petdex.dev" not in production
    assert "localStorage" not in sprite_source
    assert "sessionStorage" not in sprite_source
    assert "document.cookie" not in sprite_source
    assert 'meta.url === "PETDEX_V1"' not in sprite_source
    assert "proxyUrl(meta.url)" in sprite_source
    assert 'canvas.getContext("2d")' in sprite_source
    assert "naturalWidth !== SPEC.width || image.naturalHeight !== SPEC.height" in sprite_source
    assert "visibilitychange" in sprite_source
    assert "prefers-reduced-motion: reduce" in sprite_source


def test_canvas_never_steals_pointer_events_and_reduced_motion_css_stays_intact():
    ai_css = read(AI_CSS)
    buddy_css = read(BUDDY_CSS)
    assert "#ai-companion-fab-sprite[hidden]" in ai_css
    assert "pointer-events: none" in ai_css
    assert ".buddy-sprite-preview[hidden]" in buddy_css
    assert ".buddy-avatar-stage.buddy-sprite-ready .buddy-avatar" in buddy_css
    assert "prefers-reduced-motion: reduce" in ai_css


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required")
def test_javascript_contract_and_runtime_states():
    harness = r"""
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const source = fs.readFileSync(process.argv[1], "utf8");
const expectedStates = {
  "idle": { row: 0, frames: 6, durationMs: 1100 },
  "running-right": { row: 1, frames: 8, durationMs: 1060 },
  "running-left": { row: 2, frames: 8, durationMs: 1060 },
  "waving": { row: 3, frames: 4, durationMs: 700 },
  "jumping": { row: 4, frames: 5, durationMs: 840 },
  "failed": { row: 5, frames: 8, durationMs: 1220 },
  "waiting": { row: 6, frames: 6, durationMs: 1010 },
  "running": { row: 7, frames: 6, durationMs: 820 },
  "review": { row: 8, frames: 6, durationMs: 1030 }
};
const meta = {
  format: "PETDEX_V1",
  url: "https://minio.example/magicbook/buddy/harry-sprite-123.webp",
  columns: 8,
  rows: 9,
  frameWidth: 192,
  frameHeight: 208
};

function boot(options) {
  options = options || {};
  let currentTime = 0;
  let nextRequest = 1;
  const animationFrames = new Map();
  const documentEvents = {};
  const motionEvents = [];
  const images = [];
  const drawCalls = [];
  const clears = [];

  const canvas = {
    hidden: true,
    width: 0,
    height: 0,
    getContext: function (kind) {
      assert.equal(kind, "2d");
      return {
        clearRect: function () { clears.push(Array.from(arguments)); },
        drawImage: function () { drawCalls.push(Array.from(arguments)); }
      };
    }
  };
  const motionQuery = {
    matches: !!options.reduced,
    addEventListener: function (name, callback) {
      if (name === "change") { motionEvents.push(callback); }
    },
    removeEventListener: function (name, callback) {
      const index = motionEvents.indexOf(callback);
      if (index !== -1) { motionEvents.splice(index, 1); }
    }
  };
  function FakeImage() {
    this.naturalWidth = options.width || 1536;
    this.naturalHeight = options.height || 1872;
    this.onload = null;
    this.onerror = null;
    images.push(this);
  }
  FakeImage.prototype.decode = function () { return Promise.resolve(); };
  Object.defineProperty(FakeImage.prototype, "src", {
    get: function () { return this._src; },
    set: function (value) { this._src = value; }
  });

  const windowObject = {
    performance: { now: function () { return currentTime; } },
    document: {
      visibilityState: "visible",
      addEventListener: function (name, callback) {
        (documentEvents[name] = documentEvents[name] || []).push(callback);
      },
      removeEventListener: function (name, callback) {
        const callbacks = documentEvents[name] || [];
        const index = callbacks.indexOf(callback);
        if (index !== -1) { callbacks.splice(index, 1); }
      }
    },
    Image: FakeImage,
    requestAnimationFrame: function (callback) {
      const id = nextRequest++;
      animationFrames.set(id, callback);
      return id;
    },
    cancelAnimationFrame: function (id) { animationFrames.delete(id); },
    matchMedia: function () { return motionQuery; },
    setTimeout: function (callback, delay) {
      const handle = setTimeout(callback, delay);
      if (handle.unref) { handle.unref(); }
      return handle;
    },
    clearTimeout: clearTimeout
  };
  vm.runInNewContext(source, { window: windowObject, Date: Date }, { filename: "buddy-sprite.js" });
  assert.deepStrictEqual(JSON.parse(JSON.stringify(windowObject.MBBuddySprite.SPEC)), {
    columns: 8,
    rows: 9,
    frameWidth: 192,
    frameHeight: 208,
    width: 1536,
    height: 1872,
    states: expectedStates
  });

  return {
    api: windowObject.MBBuddySprite,
    canvas: canvas,
    images: images,
    drawCalls: drawCalls,
    animationFrames: animationFrames,
    documentEvents: documentEvents,
    motionEvents: motionEvents,
    setNow: function (value) { currentTime = value; },
    getNow: function () { return currentTime; },
    setVisibility: function (value) { windowObject.document.visibilityState = value; },
    step: function (value) {
      currentTime = value;
      const pending = Array.from(animationFrames.entries());
      animationFrames.clear();
      pending.forEach(function (entry) { entry[1](value); });
    }
  };
}

function flush() {
  return new Promise(function (resolve) { setImmediate(resolve); });
}

async function main() {
  const one = boot({});
  const proxyCalls = [];
  const readyStates = [];
  const controller = one.api.attach(one.canvas, meta, {
    proxyUrl: function (url) {
      proxyCalls.push(url);
      return "/ajax/buddy/image?src=" + encodeURIComponent(url);
    },
    onReady: function () { readyStates.push("ready"); },
    onUnavailable: function () { readyStates.push("unavailable"); }
  });
  assert.equal(one.images.length, 1);
  assert.deepStrictEqual(proxyCalls, [meta.url]);
  assert.equal(one.images[0].src, "/ajax/buddy/image?src=" + encodeURIComponent(meta.url));
  assert.equal(one.canvas.hidden, true);
  one.images[0].onload();
  await flush();
  assert.equal(one.canvas.hidden, false);
  assert.deepStrictEqual(readyStates, ["ready"]);
  assert.equal(one.animationFrames.size, 1);
  assert.deepStrictEqual(one.drawCalls.at(-1).slice(1), [0, 0, 192, 208, 0, 0, 192, 208]);

  controller.setState("thinking");
  assert.equal(one.drawCalls.at(-1)[2], 8 * 208);
  controller.setState("waiting");
  assert.equal(one.drawCalls.at(-1)[2], 6 * 208);
  controller.setState("thinking");
  controller.trigger("waving");
  assert.equal(one.drawCalls.at(-1)[2], 3 * 208);
  one.step(one.getNow() + 800);
  assert.equal(one.drawCalls.at(-1)[2], 8 * 208);

  const visibility = one.documentEvents.visibilitychange[0];
  one.setVisibility("hidden");
  one.setNow(900);
  visibility();
  assert.equal(one.animationFrames.size, 0);
  one.setVisibility("visible");
  visibility();
  assert.equal(one.animationFrames.size, 1);
  controller.destroy();
  assert.equal(one.animationFrames.size, 0);
  assert.equal(one.canvas.hidden, true);

  const rejected = [];
  const invalid = one.api.attach(one.canvas, Object.assign({}, meta, { rows: 8 }), {
    proxyUrl: function () { return "/ajax/buddy/image?src=x"; },
    onUnavailable: function () { rejected.push("missing"); }
  });
  assert.deepStrictEqual(rejected, ["missing"]);
  invalid.destroy();

  const three = boot({ width: 1536, height: 1535 });
  const failures = [];
  const badImage = three.api.attach(three.canvas, meta, {
    proxyUrl: function () { return "/ajax/buddy/image?src=x"; },
    onUnavailable: function () { failures.push("bad-size"); }
  });
  three.images[0].onload();
  await flush();
  assert.deepStrictEqual(failures, ["bad-size"]);
  assert.equal(three.canvas.hidden, true);
  assert.equal(three.images.length, 1);
  assert.equal(three.animationFrames.size, 0);
  badImage.destroy();

  const lateLoad = boot({});
  const lateFailures = [];
  const lateController = lateLoad.api.attach(lateLoad.canvas, meta, {
    proxyUrl: function () { return "/ajax/buddy/image?src=x"; },
    onUnavailable: function () { lateFailures.push("network"); }
  });
  const lateOnload = lateLoad.images[0].onload;
  lateLoad.images[0].onerror();
  lateOnload();
  await flush();
  assert.deepStrictEqual(lateFailures, ["network"]);
  assert.equal(lateLoad.canvas.hidden, true);
  assert.equal(lateLoad.animationFrames.size, 0);
  lateController.destroy();

  const reduced = boot({ reduced: true });
  const reducedController = reduced.api.attach(reduced.canvas, meta, {
    proxyUrl: function () { return "/ajax/buddy/image?src=x"; }
  });
  reduced.images[0].onload();
  await flush();
  assert.equal(reduced.animationFrames.size, 0);
  assert.equal(reduced.drawCalls.at(-1)[2], 0);
  reducedController.trigger("waving");
  assert.equal(reduced.animationFrames.size, 0);
  assert.equal(reduced.drawCalls.at(-1)[2], 3 * 208);
  reducedController.destroy();
}

main().catch(function (error) {
  console.error(error);
  process.exit(1);
});
"""
    subprocess.run(
        ["node", "-e", harness, str(SPRITE_JS)],
        cwd=ROOT,
        check=True,
        timeout=20,
    )
