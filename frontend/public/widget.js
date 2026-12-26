(function () {
  const script = document.currentScript;
  const key = script.dataset.key;
  const origin = new URL(script.src).origin;

  const button = document.createElement("button");
  button.textContent = "Chat with us";
  button.style.cssText =
    "position:fixed;bottom:20px;right:20px;padding:12px 20px;border:0;" +
    "border-radius:24px;background:#2563eb;color:#fff;cursor:pointer;z-index:9999";

  const frame = document.createElement("iframe");
  frame.src = origin + "/?key=" + encodeURIComponent(key);
  frame.title = "Support chat";
  frame.style.cssText =
    "position:fixed;bottom:80px;right:20px;width:340px;height:460px;" +
    "border:1px solid #ccc;border-radius:12px;background:#fff;display:none;z-index:9999";

  button.addEventListener("click", function () {
    frame.style.display = frame.style.display === "none" ? "block" : "none";
  });

  document.body.append(frame, button);
})();