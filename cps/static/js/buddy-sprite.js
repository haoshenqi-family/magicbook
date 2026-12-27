(function (window) {
  "use strict";

  var SPEC = {
    columns: 8,
    rows: 9,
    frameWidth: 192,
    frameHeight: 208,
    width: 1536,
    height: 1872,
    states: {
      "idle": { row: 0, frames: 6, durationMs: 1100 },
      "running-right": { row: 1, frames: 8, durationMs: 1060 },
      "running-left": { row: 2, frames: 8, durationMs: 1060 },
      "waving": { row: 3, frames: 4, durationMs: 700 },
      "jumping": { row: 4, frames: 5, durationMs: 840 },
      "failed": { row: 5, frames: 8, durationMs: 1220 },
      "waiting": { row: 6, frames: 6, durationMs: 1010 },
      "running": { row: 7, frames: 6, durationMs: 820 },
      "review": { row: 8, frames: 6, durationMs: 1030 }
    }
  };

  var BASE_STATES = {
    idle: "idle",
    thinking: "review",
    waiting: "waiting"
  };

  function hasOwn(object, key) {
    return Object.prototype.hasOwnProperty.call(object, key);
  }

  function isSameOriginPath(url) {
    return typeof url === "string" && /^\/(?!\/)/.test(url);
  }

  function validMeta(meta) {
    return !!meta
      && meta.format === "PETDEX_V1"
      && typeof meta.url === "string"
      && meta.url.length > 0
      && meta.columns === SPEC.columns
      && meta.rows === SPEC.rows
      && meta.frameWidth === SPEC.frameWidth
      && meta.frameHeight === SPEC.frameHeight;
  }

  function attach(canvas, meta, options) {
    options = options || {};
    var context = null;
    var atlas = null;
    var ready = false;
    var failed = false;
    var destroyed = false;
    var unavailableReported = false;
    var externallyPaused = !!options.paused;
    var baseState = "idle";
    var transientState = null;
    var pendingTransient = null;
    var frameRequest = 0;
    var stateStartedAt = 0;
    var transientStartedAt = 0;
    var transientTimer = 0;
    var loadTimer = 0;
    var motionQuery = null;

    function now() {
      if (window.performance && typeof window.performance.now === "function") {
        return window.performance.now();
      }
      return Date.now();
    }

    function currentTime() {
      return now();
    }

    function reducedMotion() {
      return !!(motionQuery && motionQuery.matches);
    }

    function pageHidden() {
      return !!(window.document && window.document.visibilityState === "hidden");
    }

    function clearCanvas() {
      if (context) {
        context.clearRect(0, 0, SPEC.frameWidth, SPEC.frameHeight);
      }
    }

    function cancelFrame() {
      if (frameRequest && typeof window.cancelAnimationFrame === "function") {
        window.cancelAnimationFrame(frameRequest);
      }
      frameRequest = 0;
    }

    function clearTransientTimer() {
      if (transientTimer) {
        window.clearTimeout(transientTimer);
      }
      transientTimer = 0;
    }

    function activeState() {
      return transientState || BASE_STATES[baseState] || "idle";
    }

    function resetStateClock() {
      var started = currentTime();
      stateStartedAt = started;
      if (transientState) {
        transientStartedAt = started;
      }
    }

    function finishTransientIfDue(timestamp) {
      if (!transientState) {
        return;
      }
      var transient = SPEC.states[transientState];
      if (timestamp - transientStartedAt < transient.durationMs) {
        return;
      }
      transientState = null;
      transientStartedAt = 0;
      stateStartedAt = timestamp;
    }

    function draw(timestamp) {
      if (!ready || !atlas || !context) {
        return;
      }
      finishTransientIfDue(timestamp);
      var stateName = activeState();
      var state = SPEC.states[stateName] || SPEC.states.idle;
      var activeStartedAt = transientState ? transientStartedAt : stateStartedAt;
      var elapsed = Math.max(0, timestamp - activeStartedAt);
      var frame = Math.min(
        state.frames - 1,
        Math.floor((elapsed % state.durationMs) / state.durationMs * state.frames)
      );
      context.clearRect(0, 0, SPEC.frameWidth, SPEC.frameHeight);
      context.drawImage(
        atlas,
        frame * SPEC.frameWidth,
        state.row * SPEC.frameHeight,
        SPEC.frameWidth,
        SPEC.frameHeight,
        0,
        0,
        SPEC.frameWidth,
        SPEC.frameHeight
      );
    }

    function shouldAnimate() {
      return ready
        && !destroyed
        && !externallyPaused
        && !pageHidden()
        && !reducedMotion()
        && typeof window.requestAnimationFrame === "function";
    }

    function scheduleReducedState() {
      if (!ready || destroyed || externallyPaused || pageHidden()) {
        return;
      }
      draw(currentTime());
      clearTransientTimer();
      if (!transientState) {
        return;
      }
      var remaining = SPEC.states[transientState].durationMs;
      transientTimer = window.setTimeout(function () {
        if (destroyed || !transientState) {
          return;
        }
        transientState = null;
        transientStartedAt = 0;
        stateStartedAt = currentTime();
        draw(stateStartedAt);
      }, remaining);
    }

    function tick(timestamp) {
      frameRequest = 0;
      if (!shouldAnimate()) {
        return;
      }
      draw(timestamp);
      frameRequest = window.requestAnimationFrame(tick);
    }

    function schedule() {
      cancelFrame();
      clearTransientTimer();
      if (!ready || destroyed) {
        return;
      }
      if (!shouldAnimate()) {
        if (reducedMotion() && !externallyPaused && !pageHidden()) {
          resetStateClock();
          scheduleReducedState();
        }
        return;
      }
      resetStateClock();
      draw(stateStartedAt);
      frameRequest = window.requestAnimationFrame(tick);
    }

    function reportUnavailable() {
      if (unavailableReported || destroyed) {
        return;
      }
      unavailableReported = true;
      if (typeof options.onUnavailable === "function") {
        try {
          options.onUnavailable();
        } catch (ignored) {
          // 动画降级不能反向打断宿主页面。
        }
      }
    }

    function fail() {
      if (destroyed || failed) {
        return;
      }
      failed = true;
      ready = false;
      cancelFrame();
      clearTransientTimer();
      if (loadTimer) {
        window.clearTimeout(loadTimer);
        loadTimer = 0;
      }
      clearCanvas();
      canvas.hidden = true;
      if (image) {
        image.onload = null;
        image.onerror = null;
      }
      reportUnavailable();
    }

    function startTransient(stateName) {
      transientState = stateName;
      resetStateClock();
      schedule();
    }

    function onVisibilityChange() {
      schedule();
    }

    function onMotionChange() {
      schedule();
    }

    function verifyAndActivate(image) {
      if (destroyed || failed) {
        return;
      }
      if (image.naturalWidth !== SPEC.width || image.naturalHeight !== SPEC.height) {
        fail();
        return;
      }
      var probeAtlas = image;
      var activate = function () {
        if (destroyed || failed) {
          return;
        }
        if (loadTimer) {
          window.clearTimeout(loadTimer);
          loadTimer = 0;
        }
        atlas = probeAtlas;
        ready = true;
        unavailableReported = false;
        canvas.hidden = false;
        stateStartedAt = currentTime();
        if (pendingTransient) {
          transientState = pendingTransient;
          pendingTransient = null;
          transientStartedAt = stateStartedAt;
        }
        draw(stateStartedAt);
        if (typeof options.onReady === "function") {
          try {
            options.onReady();
          } catch (ignored) {
            // ready 回调属于宿主样式接管，不能破坏渲染循环。
          }
        }
        schedule();
      };
      if (typeof image.decode !== "function") {
        fail();
        return;
      }
      image.decode().then(activate).catch(fail);
    }

    var controller = {
      setState: function (stateName) {
        if (destroyed || !hasOwn(BASE_STATES, stateName)) {
          return;
        }
        baseState = stateName;
        if (transientState) {
          return;
        }
        stateStartedAt = currentTime();
        schedule();
      },
      trigger: function (stateName) {
        if (destroyed || !hasOwn(SPEC.states, stateName)) {
          return;
        }
        if (!ready) {
          pendingTransient = stateName;
          return;
        }
        startTransient(stateName);
      },
      setPaused: function (paused) {
        if (destroyed) {
          return;
        }
        externallyPaused = !!paused;
        schedule();
      },
      destroy: function () {
        if (destroyed) {
          return;
        }
        destroyed = true;
        ready = false;
        cancelFrame();
        clearTransientTimer();
        if (loadTimer) {
          window.clearTimeout(loadTimer);
          loadTimer = 0;
        }
        clearCanvas();
        canvas.hidden = true;
        if (window.document && window.document.removeEventListener) {
          window.document.removeEventListener("visibilitychange", onVisibilityChange);
        }
        if (motionQuery) {
          if (typeof motionQuery.removeEventListener === "function") {
            motionQuery.removeEventListener("change", onMotionChange);
          } else if (typeof motionQuery.removeListener === "function") {
            motionQuery.removeListener(onMotionChange);
          }
        }
        if (atlas) {
          atlas = null;
        }
        image = null;
        context = null;
      }
    };

    if (!canvas || typeof canvas.getContext !== "function") {
      if (canvas) {
        canvas.hidden = true;
      }
      reportUnavailable();
      return controller;
    }
    if (!validMeta(meta)
        || typeof options.proxyUrl !== "function"
        || typeof window.Image !== "function"
        || typeof window.requestAnimationFrame !== "function") {
      canvas.hidden = true;
      reportUnavailable();
      return controller;
    }
    var proxiedUrl = options.proxyUrl(meta.url);
    if (!isSameOriginPath(proxiedUrl)) {
      canvas.hidden = true;
      reportUnavailable();
      return controller;
    }

    canvas.width = SPEC.frameWidth;
    canvas.height = SPEC.frameHeight;
    canvas.hidden = true;
    context = canvas.getContext("2d");
    if (!context) {
      reportUnavailable();
      return controller;
    }

    if (typeof window.matchMedia === "function") {
      motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
      if (typeof motionQuery.addEventListener === "function") {
        motionQuery.addEventListener("change", onMotionChange);
      } else if (typeof motionQuery.addListener === "function") {
        motionQuery.addListener(onMotionChange);
      }
    }
    if (window.document && window.document.addEventListener) {
      window.document.addEventListener("visibilitychange", onVisibilityChange);
    }

    var image = new window.Image();
    image.decoding = "async";
    image.onload = function () {
      if (destroyed) {
        return;
      }
      verifyAndActivate(image);
    };
    image.onerror = fail;
    // R302：同源代理首次加载多张 atlas 在弱网/中转链路上 12 秒会误判失败并永久回退静态图。
    loadTimer = window.setTimeout(fail, Number(options.timeoutMs) > 0 ? Number(options.timeoutMs) : 30000);
    image.src = proxiedUrl;

    return controller;
  }

  window.MBBuddySprite = {
    SPEC: SPEC,
    attach: attach
  };
})(window);
