/* global window, document */
/**
 * R296 全站键盘快捷键：空格播放/暂停，Esc 关闭没有原生键盘支持的自绘弹框。
 *
 * Why：阅读器音频在独立状态机里，不能直接切一个 <audio>，否则按钮、队列与
 * 实际播放状态会脱节；EPUB 正文的键盘事件也不会冒泡到主文档。
 *
 * How：优先调用页面已有的播放控制，仅在没有专用播放器时操作原生媒体元素。
 * 弹框沿用其关闭按钮，保留焦点恢复、ARIA 与后续队列处理；阅读器自有的
 * 划词气泡与批注 Esc 分层仍由原模块处理。
 */
(function () {
    "use strict";

    function isEditable(el) {
        if (!el) return false;
        var tag = (el.tagName || "").toLowerCase();
        return tag === "input" || tag === "textarea" || tag === "select"
            || el.isContentEditable === true;
    }

    function ownsKeyboard(el) {
        if (!el) return false;
        var tag = (el.tagName || "").toLowerCase();
        return tag === "button" || (tag === "a" && el.hasAttribute("href"))
            || el.getAttribute("role") === "button";
    }

    function isVisible(el) {
        return !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
    }

    function isSpace(event) {
        return event.key === " " || event.key === "Spacebar" || event.code === "Space";
    }

    function callPlaybackToggle(controller) {
        return !!(controller && typeof controller.togglePlayback === "function"
            && controller.togglePlayback());
    }

    function clickIfPresent(selector) {
        var control = document.querySelector(selector);
        if (!control || !isVisible(control)) return false;
        control.click();
        return true;
    }

    function toggleNativeMedia() {
        var nodes = document.querySelectorAll("audio, video");
        var paused = null;
        for (var i = 0; i < nodes.length; i++) {
            var media = nodes[i];
            if (!media.currentSrc && !media.getAttribute("src")) continue;
            if (!media.paused) {
                media.pause();
                return true;
            }
            if (!paused && isVisible(media)) paused = media;
        }
        if (!paused) return false;
        var played = paused.play();
        if (played && typeof played.catch === "function") played.catch(function () {});
        return true;
    }

    function togglePlayback() {
        // 单段朗读与划词发音不使用 #tts-book，必须走各自的状态机。
        if (callPlaybackToggle(window.ReaderTts)) return true;
        if (callPlaybackToggle(window.ReaderSelection)) return true;
        if (clickIfPresent("#tts-book")) return true;
        if (clickIfPresent("#nce-play")) return true;
        if (clickIfPresent(".sm2-inline-button.sm2-icon-play-pause")) return true;
        return toggleNativeMedia();
    }

    function openOverlay() {
        return document.querySelector(".modal.in, .modal.md-show, dialog[open], "
            + "#ai-companion-drawer.open, #buddy-mail-popover.open, "
            + "#ach-unlock-modal:not(.hidden), #onb-bubble, #onb-invite");
    }

    function onSpace(event) {
        if (event.defaultPrevented || event.repeat || event.isComposing) return;
        if (openOverlay() || isEditable(event.target) || ownsKeyboard(event.target)) return;
        if (togglePlayback()) event.preventDefault();
    }

    function closeSettings() {
        var modal = document.querySelector(".modal.md-show");
        if (!modal) return false;
        var restore = document.getElementById("mainContent") || document.body;
        // kthoom 的关闭按钮负责恢复正文焦点；EPUB 没有该按钮时这里补齐，
        // 否则焦点留在隐藏控件里，空格会继续触发控件的原生行为。
        var closer = modal.querySelector(".closer");
        if (closer) closer.click();
        modal.classList.remove("md-show");
        if (restore && restore.focus) restore.focus();
        return true;
    }

    function closeOverlayOnEscape() {
        if (closeSettings()) return true;
        var mail = document.getElementById("buddy-mail-popover");
        if (mail && mail.classList.contains("open")) {
            var mailCloser = document.getElementById("buddy-mail-close");
            if (mailCloser) mailCloser.click();
            else mail.classList.remove("open");
            return true;
        }
        var drawer = document.getElementById("ai-companion-drawer");
        if (drawer && drawer.classList.contains("open")) {
            var drawerCloser = document.getElementById("ai-companion-close");
            if (drawerCloser) drawerCloser.click();
            else drawer.classList.remove("open");
            return true;
        }
        var modal = document.querySelector(".modal.in");
        if (!modal || modal.getAttribute("data-keyboard") === "false") return false;
        if (window.jQuery && typeof window.jQuery.fn.modal === "function") {
            window.jQuery(modal).modal("hide");
        } else {
            var dismiss = modal.querySelector("[data-dismiss='modal'], .closer");
            if (dismiss) dismiss.click();
            modal.classList.remove("in");
        }
        return true;
    }

    function onKeydown(event) {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        if (isSpace(event)) onSpace(event);
        else if (event.key === "Escape" && !event.defaultPrevented && !event.isComposing) {
            if (closeOverlayOnEscape()) event.preventDefault();
        }
    }

    function onFrameKeydown(event) {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        if (isSpace(event)) {
            if (event.defaultPrevented || event.repeat || event.isComposing
                || isEditable(event.target) || ownsKeyboard(event.target)) return;
            if (window.parent && window.parent.document) {
                var forwarded = new window.parent.CustomEvent(
                    "mb-shortcuts:frame-space", {cancelable: true});
                window.parent.document.dispatchEvent(forwarded);
                if (forwarded.defaultPrevented) event.preventDefault();
                else onSpace(event);
            }
        }
        else if (event.key === "Escape" && !event.isComposing) {
            if (window.parent && window.parent.document) {
                window.parent.document.dispatchEvent(
                    new window.parent.CustomEvent("mb-shortcuts:frame-escape"));
            }
        }
    }

    function handleFrameEscape() {
        var translationOpen = window.ReaderTranslation && window.ReaderTranslation.isOpen();
        var selectionOpen = window.ReaderSelection
            && (window.ReaderSelection.isPopoverOpen() || window.ReaderSelection.isMenuOpen());
        if (translationOpen || selectionOpen) return;
        if (closeOverlayOnEscape()) return;
        document.dispatchEvent(new window.KeyboardEvent("keydown", {
            key: "Escape", bubbles: false, cancelable: true
        }));
    }

    document.addEventListener("keydown", onKeydown);
    document.addEventListener("mb-shortcuts:frame-space", function (event) {
        // 可取消的中继事件把结果带回正文 iframe，避免空格触发默认滚屏。
        if (!openOverlay() && togglePlayback()) event.preventDefault();
    });
    document.addEventListener("mb-shortcuts:frame-escape", handleFrameEscape);

    window.MBShortcuts = {
        bindFrame: function (doc) {
            if (!doc || !doc.defaultView) return;
            var frame = doc.defaultView;
            if (frame !== window && frame.__mbShortcutsBound) return;
            frame.__mbShortcutsBound = true;
            doc.addEventListener("keydown", onFrameKeydown);
        }
    };
})();
