const SPORTS_FEED_URL =
  "https://raw.githubusercontent.com/bushmr263-ship-it/PB.SPORTS-COLLECTION/main/sports.json";

let previousSignature = "";

async function loadSportsChannels(containerId = "sports-list") {
  try {
    const res = await fetch(`${SPORTS_FEED_URL}?t=${Date.now()}`, {
      cache: "no-store"
    });
    if (!res.ok) throw new Error("Feed fetch failed");

    const channels = await res.json();
    const signature = JSON.stringify(channels);

    // নতুন চ্যানেল বা পরিবর্তন না হলে অযথা DOM রি-রেন্ডার করবে না
    if (signature === previousSignature) return;
    previousSignature = signature;

    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = channels
      .map(
        (ch, idx) => `
          <button class="channel-card" data-index="${idx}" data-url="${ch.url}">
            ${ch.logo ? `<img src="${ch.logo}" alt="${ch.name}" />` : ""}
            <span>${ch.name}</span>
          </button>
        `
      )
      .join("");
  } catch (err) {
    console.error("Sports feed error:", err);
  }
}

// প্রথমবার লোড + প্রতি ৬০ সেকেন্ডে নতুন চ্যানেল চেক
loadSportsChannels();
setInterval(loadSportsChannels, 60000);
