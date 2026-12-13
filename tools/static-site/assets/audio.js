(function () {
  "use strict";
  var shell = document.querySelector(".audio-shell");
  if (!shell) return;
  var status = document.createElement("div");
  status.className = "audio-status";
  status.textContent = "正在加载课程音频…";
  var audio = document.createElement("audio");
  audio.controls = true;
  audio.preload = "metadata";
  var source = document.createElement("source");
  source.src = shell.dataset.src;
  source.type = "audio/mpeg";
  audio.appendChild(source);
  shell.appendChild(audio);
  shell.appendChild(status);
  audio.addEventListener("canplay", function () {
    status.textContent = "音频已就绪";
  });
  audio.addEventListener("error", function () {
    status.textContent = "音频暂时不可用，可阅读原文。";
    status.classList.add("error");
  });
}());
