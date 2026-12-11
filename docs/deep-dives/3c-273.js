(() => {
  const video = document.getElementById("jet-movie");
  const gif = document.getElementById("jet-gif");
  const gifToggle = document.getElementById("jet-mode");
  const message = document.getElementById("jet-message");
  const controls = document.getElementById("jet-controls");
  const slider = document.getElementById("jet-epoch");
  const readout = document.getElementById("jet-date");
  const gifUrl = document.getElementById("jet-gif-download").href;
  let ready = false;
  let localVideo;
  let seekRequest = 0;

  function showVideo() {
    gif.hidden = true;
    gif.removeAttribute("src");
    video.hidden = false;
    controls.hidden = !ready;
    gifToggle.textContent = "Play full-resolution GIF";
    gifToggle.setAttribute("aria-pressed", "false");
  }

  gifToggle.hidden = false;
  gifToggle.addEventListener("click", () => {
    if (!gif.hidden) {
      showVideo();
      return;
    }
    video.pause();
    gifToggle.disabled = true;
    message.textContent = "Loading the full-resolution GIF…";
    gif.onload = () => {
      video.hidden = true;
      controls.hidden = true;
      gif.hidden = false;
      gifToggle.disabled = false;
      gifToggle.textContent = "Return to video and date controls";
      gifToggle.setAttribute("aria-pressed", "true");
      message.textContent = "";
    };
    gif.onerror = () => {
      showVideo();
      gifToggle.disabled = false;
      message.textContent = "The GIF could not load. The video is still available.";
    };
    gif.src = gifUrl;
  });

  async function enableScrubber() {
    const response = await fetch(document.getElementById("jet-receipt").href);
    if (!response.ok) return;
    const { kept: dates, intro_seconds: intro, held_seconds: hold } = await response.json();
    slider.max = dates.length - 1;

    function displayDate(index) {
      const date = dates[index];
      slider.value = index;
      slider.setAttribute("aria-valuetext", date);
      readout.value = date;
    }

    function loadLocalVideo() {
      // Some static servers do not support byte ranges. A complete local copy
      // of the small MP4 still lets the visitor seek to each observation.
      if (!localVideo) {
        localVideo = fetch(video.currentSrc)
          .then(response => {
            if (!response.ok) throw new Error("Video download failed");
            return response.blob();
          })
          .then(blob => new Promise((resolve, reject) => {
            video.addEventListener("loadedmetadata", resolve, { once: true });
            video.addEventListener("error", reject, { once: true });
            video.src = URL.createObjectURL(blob);
          }));
      }
      return localVideo;
    }

    async function seekTo(index) {
      const request = ++seekRequest;
      const time = index < 0 ? 0 : intro + (index + 0.25) * hold;
      video.pause();
      try {
        const ranges = video.seekable;
        const available = Array.from({ length: ranges.length }, (_, i) => i)
          .some(i => ranges.start(i) <= time && time <= ranges.end(i));
        if (!available) await loadLocalVideo();
        if (request !== seekRequest) return;
        video.currentTime = time;
        if (index >= 0) displayDate(index);
      } catch {
        message.textContent = "Could not seek to that observation. Try the video’s playback controls.";
      }
    }

    slider.addEventListener("input", () => seekTo(Number(slider.value)));
    controls.querySelectorAll("[data-epoch]").forEach(button => {
      button.addEventListener("click", () => seekTo(dates.indexOf(button.dataset.epoch)));
    });
    video.addEventListener("timeupdate", () => {
      const index = Math.floor((video.currentTime - intro + 1e-6) / hold);
      if (index < 0) {
        displayDate(0);
        readout.value = "Hubble · 2014";
      } else {
        displayDate(Math.min(index, dates.length - 1));
      }
    });
    displayDate(0);
    readout.value = "Hubble · 2014";
    ready = true;
    controls.hidden = video.hidden;
  }

  function loadScrubber() {
    enableScrubber().catch(() => {
      // The native playback controls and downloads remain available.
    });
  }

  if (video.readyState >= 1) {
    loadScrubber();
  } else {
    video.addEventListener("loadedmetadata", loadScrubber, { once: true });
  }
})();
