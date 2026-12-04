
const STATUS_URL = "./status.json";
const labels = {
  LIVE: "配信中",
  OFFLINE: "オフライン",
  UNKNOWN: "確認不能"
};

let creators = [];
let isLoading = false;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[ch]);
}

function profileUrl(username) {
  const clean = String(username || "").replace(/^@/, "");
  return "https://www.tiktok.com/@" + encodeURIComponent(clean);
}

function render() {
  const q = document.getElementById("search").value.trim().toLowerCase();

  const filtered = creators.filter(c =>
    String(c.name || "").toLowerCase().includes(q) ||
    String(c.username || "").toLowerCase().includes(q)
  );

  const rank = { LIVE: 0, OFFLINE: 1, UNKNOWN: 2 };

  filtered.sort((a, b) =>
    (rank[a.status] ?? 2) - (rank[b.status] ?? 2) ||
    String(a.name || a.username).localeCompare(
      String(b.name || b.username), "ja"
    )
  );

  document.getElementById("live-count").textContent =
    creators.filter(c => c.status === "LIVE").length;

  document.getElementById("offline-count").textContent =
    creators.filter(c => c.status === "OFFLINE").length;

  document.getElementById("unknown-count").textContent =
    creators.filter(c => c.status === "UNKNOWN").length;

  const list = document.getElementById("creator-list");

  if (!filtered.length) {
    list.innerHTML = `<p class="message">${
      creators.length
        ? "検索結果がありません。"
        : "登録クリエイターがいません。creators.json に登録してください。"
    }</p>`;
    return;
  }

  list.innerHTML = filtered.map(c => {
    const status = ["LIVE", "OFFLINE", "UNKNOWN"].includes(c.status)
      ? c.status
      : "UNKNOWN";

    const checked = c.checked_at
      ? new Date(c.checked_at).toLocaleString("ja-JP")
      : "未確認";

    return `<article class="creator">
      <div class="creator-main">
        <div class="creator-name">${escapeHtml(c.name || c.username)}</div>
        <div class="creator-id">
          <a href="${profileUrl(c.username)}"
             target="_blank"
             rel="noopener noreferrer">@${escapeHtml(c.username)}</a>
        </div>
      </div>
      <div class="right">
        <span class="state state-${status}">${labels[status]}</span>
        <div class="checked">最終確認：${escapeHtml(checked)}</div>
      </div>
    </article>`;
  }).join("");
}

async function loadData(showMessage = true) {
  if (isLoading) return;

  isLoading = true;

  const button = document.getElementById("refresh");
  const originalText = button.textContent;

  button.disabled = true;
  button.textContent = "更新中…";

  try {
    const response = await fetch(
      `${STATUS_URL}?t=${Date.now()}`,
      { cache: "no-store" }
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();

    if (!Array.isArray(data.creators)) {
      throw new Error("データ形式が正しくありません");
    }

    creators = data.creators;

    const generatedAt = data.generated_at
      ? new Date(data.generated_at).toLocaleString("ja-JP")
      : "不明";

    document.getElementById("updated").textContent =
      `公開データ生成：${generatedAt} ・ ${creators.length}人`;

    render();

  } catch (error) {
    document.getElementById("updated").textContent =
      "更新に失敗しました。時間をおいて再度お試しください。";

    if (showMessage && creators.length === 0) {
      document.getElementById("creator-list").innerHTML =
        `<p class="message">
          データ取得エラー：${escapeHtml(error.message)}<br>
          Pagesの公開状態とstatus.jsonを確認してください。
        </p>`;
    }

  } finally {
    button.disabled = false;
    button.textContent = originalText;
    isLoading = false;
  }
}

document.getElementById("refresh").addEventListener("click", () => {
  loadData();
});

document.getElementById("search").addEventListener("input", render);

// ページを開いたときに読み込み
loadData();

// 60秒ごとに公開データを自動で読み直す
setInterval(() => {
  loadData(false);
}, 60 * 1000);
